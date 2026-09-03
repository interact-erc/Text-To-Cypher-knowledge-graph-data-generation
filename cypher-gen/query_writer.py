from query import SingleQuery, UnionQuery, ComparisonQuery, CallSubQuery, YesNoQuery
from utils import (
    get_entity_value_string,
    get_opposite_relation_node,
    CONSTRAINT_STRING_MATCHING,
    VARIABLE_NAMES,
)
from nl_provider import BaseCypherNLProvider
from graph import Node, Answer
import copy


class CypherBaseGraphWriter:

    def __init__(self, graph, classes=None, relations=None):
        self.nlprov = BaseCypherNLProvider()
        self.graph = graph
        self.classes = classes
        self.relations = relations

    def _get_casting_enclosure(self, clause, node_class, prop, is_rel=False):
        if not self.classes or not self.relations:
            return clause
        if is_rel:
            if node_class not in self.relations:
                return clause
            if prop not in self.relations[node_class]["properties"]:
                return clause
            casting = self.relations[node_class]["properties"][prop].get(
                "casting", False
            )
            datatype = self.relations[node_class]["properties"][prop].get("type", None)
        else:
            if node_class not in self.classes:
                return clause
            if prop not in self.classes[node_class]["properties"]:
                return clause
            casting = self.classes[node_class]["properties"][prop].get("casting", False)
            datatype = self.classes[node_class]["properties"][prop].get("type", None)
        if casting:
            if datatype == "INTEGER":
                clause = f"toInteger({clause})"
            elif datatype == "FLOAT":
                clause = f"toFloat({clause})"
            # TODO implement DATES with APOC
        return clause

    def _get_constraint_string(self, constraint, datatype):
        if constraint == "=" and datatype.startswith("LIST["):
            return "IN"
        return constraint

    def _get_query_property_declaration(self, node, variable_name, is_rel=False):
        declarations = []
        for prop in node.properties:
            declaration = ""
            value_string = (
                get_entity_value_string(prop.value, prop.component_datatype)
                if prop.component
                else get_entity_value_string(prop.value, prop.datatype)
            )
            variab_clause = f"{variable_name}{node.id}.{prop.name}"
            variab_clause = self._get_casting_enclosure(
                variab_clause, node.name, prop.name, is_rel=is_rel
            )
            if prop.component:
                if prop.component == "DATE":
                    variab_clause = f"date({variab_clause})"
                else:
                    variab_clause = f"{variab_clause}.{prop.component}"
            negation = "NOT " if prop.negation else ""
            if prop.datatype.startswith("LIST["):
                constraint = self._get_constraint_string(prop.constraint, prop.datatype)
                declaration += f"{negation}{value_string} {constraint} {variab_clause}"
            elif prop.is_null:
                declaration += f"{variab_clause} IS {negation}NULL"
            else:
                declaration += (
                    f"{negation}{variab_clause} {prop.constraint} {value_string}"
                )
            declarations.append(declaration)

        and_declarations = [
            i for i, j in zip(declarations, node.properties) if not j.or_disjunction
        ]
        or_declarations = [
            i for i, j in zip(declarations, node.properties) if j.or_disjunction
        ]
        and_decl = " AND ".join(and_declarations)
        or_decl = " AND ".join(or_declarations)

        if and_decl and or_decl:
            if len(and_declarations) > 1:
                and_decl = f"({and_decl})"
            if len(or_declarations) > 1:
                or_decl = f"({or_decl})"
            declaration = f"{and_decl} OR {or_decl}"
        elif and_decl:
            declaration = and_decl
        elif or_decl:
            declaration = or_decl

        return " WHERE " + declaration

    def _get_query_node_declaration(self, node):
        declaration = f"{self.graph.variable_name}{node.id}:{node.name}"
        if node.properties:
            declaration += self._get_query_property_declaration(
                node, self.graph.variable_name
            )
        return declaration

    def _get_relation_hop_name(self, relation):
        name = ""
        if relation.name:
            name += relation.name
        name = f"{name}*{relation.hop_min}"
        if relation.hop_max:
            name += f"..{relation.hop_max}"
        return name

    def _get_query_relation_declaration(self, relation):
        rel_letter = ""
        for i in self.graph.answers:
            if i.relation_answer and i.node_id == relation.id:
                rel_letter = f"{self.graph.relation_variable_name}{i.node_id}"

        relation_names = relation.name
        if relation.hop_min:
            relation_names = self._get_relation_hop_name(relation)

        if relation.multi_rel:
            if not relation.multi_rel_names:
                return f"{rel_letter}"
            relation_names += "|" + "|".join(relation.multi_rel_names)

        declaration = f"{rel_letter}:{relation_names}"
        if declaration.startswith(":*"):
            declaration = declaration[1:]
        if relation.properties or relation.aggregators:
            declaration = f"r{relation.id}:{relation_names}"
        if relation.properties:
            declaration += self._get_query_property_declaration(
                relation, self.graph.relation_variable_name, is_rel=True
            )
        return declaration

    def _get_directional_relations_arrows(self, from_node, to_node, relation):
        if from_node.name != to_node.name:
            return "", ""
        if relation.in_node.id == from_node.id:
            return "", ">"
        return "<", ""

    def _get_recursive_chain_lines(self, chain_line, from_relation, node):
        node_decl = self._get_query_node_declaration(node)
        if node.is_edge_node:
            return [chain_line + f"({node_decl})"]

        query_lines = []
        expand_beyond_first_chain = False
        for rel in node.relations:
            if rel != from_relation:
                rel_decl = self._get_query_relation_declaration(rel)
                to_node = get_opposite_relation_node(rel, node)
                arrow_left, arrow_right = self._get_directional_relations_arrows(
                    node, to_node, rel
                )
                if not expand_beyond_first_chain:
                    new_chain = f"{chain_line}({node_decl}){arrow_left}-[{rel_decl}]-{arrow_right}"
                    expand_beyond_first_chain = True
                else:
                    new_chain = (
                        f"MATCH ({node_decl}){arrow_left}-[{rel_decl}]-{arrow_right}"
                    )
                if rel.optional_match:
                    optional_chain = f"OPTIONAL MATCH ({node_decl}){arrow_left}-[{self._get_query_relation_declaration(rel)}]-{arrow_right}({self._get_query_node_declaration(to_node)})"
                    query_lines += [f"{chain_line}({node_decl})", optional_chain]
                else:
                    query_lines += self._get_recursive_chain_lines(
                        new_chain, rel, to_node
                    )

        return query_lines

    def _get_loop_rel_line(self, rel):
        in_node = rel.in_node
        to_node = rel.out_node
        arrow_left, arrow_right = self._get_directional_relations_arrows(
            in_node, to_node, rel
        )
        in_node_decl = f"{self.graph.variable_name}{in_node.id}:{in_node.name}"
        out_node_decl = f"{self.graph.variable_name}{to_node.id}:{to_node.name}"
        line = f"MATCH ({in_node_decl}){arrow_left}-[{self._get_query_relation_declaration(rel)}]-{arrow_right}({out_node_decl})"
        return [line]

    def _get_match_lines(self):
        query_lines = []
        node = self.graph.root_node
        first_match = f"MATCH ({self._get_query_node_declaration(node)})"
        if len(node.relations) == 0:  # it's a one node graph query
            return [first_match]

        for rel in node.relations:
            to_node = get_opposite_relation_node(rel, node)
            arrow_left, arrow_right = self._get_directional_relations_arrows(
                node, to_node, rel
            )
            if rel.optional_match:
                chain = f"OPTIONAL {first_match}{arrow_left}-[{self._get_query_relation_declaration(rel)}]-{arrow_right}({self._get_query_node_declaration(to_node)})"
                query_lines += [first_match, chain]
            else:
                chain = f"{first_match}{arrow_left}-[{self._get_query_relation_declaration(rel)}]-{arrow_right}"
                query_lines += self._get_recursive_chain_lines(chain, rel, to_node)

        if self.graph.loop_relation:
            query_lines += self._get_loop_rel_line(self.graph.loop_relation)

        return query_lines

    def _node_has_negation_property(self, node):
        for prop in node.properties:
            if prop.negation:
                return True
        return False

    def _are_node_on_same_path(self, a, b):
        # True if one is ancestor of the other with respect to root
        root_node = self.graph.root_node

        def recursive_update_descendant(node, descs, from_rel):
            new_descs = []
            for rel in node.relations:
                if rel != from_rel:
                    opp_node = get_opposite_relation_node(rel, node)
                    new_descs += [opp_node.id]
                    new_descs += recursive_update_descendant(opp_node, descs, rel)

            descs[node.id] += new_descs
            return new_descs

        descendants = [[] for _ in self.graph.nodes]
        recursive_update_descendant(root_node, descendants, None)

        if b.id in descendants[a.id] or a.id in descendants[b.id]:
            return True

        return False

    def _get_avoid_duplicate_nodes_lines(self):
        lines = []
        nodes = self.graph.nodes
        connected_pairs = (
            set()
        )  # if nodes are connected by a relation they don't need to be specified as different
        for rel in self.graph.relations:
            a, b = rel.in_node.id, rel.out_node.id
            connected_pairs.add((a, b))
            connected_pairs.add((b, a))

        duplicates = []
        for i in range(len(nodes)):
            for j in range(i + 1, len(nodes)):
                a = nodes[i]
                b = nodes[j]
                if a.name == b.name:
                    if (a.id, b.id) in connected_pairs:
                        continue

                    if self._node_has_negation_property(
                        a
                    ) or self._node_has_negation_property(b):
                        if self._are_node_on_same_path(a, b):
                            # if there is a negation property, only require nodes different if on same path
                            duplicates.append((nodes[i].id, nodes[j].id))
                    else:
                        duplicates.append((nodes[i].id, nodes[j].id))

        if duplicates:
            duplicates = [
                f"{self.graph.variable_name}{i[0]} <> {self.graph.variable_name}{i[1]}"
                for i in duplicates
            ]
            duplicates = " AND ".join(duplicates)
            return [f"WHERE {duplicates}"]

        return lines

    def _get_query_aggregator_with_declarations(
        self, aggregator, node, relation_aggr=False
    ):
        with_line_2 = ""
        with_line = ""
        ans_ids = set()
        if relation_aggr:
            node_variable = f"{self.graph.relation_variable_name}{node.id}"
        else:
            node_variable = f"{self.graph.variable_name}{node.id}"
        if aggregator.property.name:
            node_variable += f".{aggregator.property.name}"
            node_variable = self._get_casting_enclosure(
                node_variable, node.name, aggregator.property.name, is_rel=relation_aggr
            )
            if aggregator.property.component:
                if aggregator.property.component == "DATE":
                    node_variable = f"date({node_variable})"
                else:
                    node_variable += f".{aggregator.property.component}"
        avn = (
            self.graph.aggregator_relation_variable_name
            if relation_aggr
            else self.graph.aggregator_variable_name
        )
        agg_var = f"{avn}{node.id}_{aggregator.property.id}"
        aggr_name = aggregator.name
        # if aggr_name == "COUNT":
        #    aggr_name = "size"
        distinct = ""
        if aggr_name == "COUNT":
            distinct = "DISTINCT "
        wi = f"{aggr_name}({distinct}{node_variable}) AS {agg_var}"
        with_line_2 = wi
        if aggregator.outer_aggregator_name:
            if aggregator.outer_aggregator_name == "SUM":
                wi_2 = f"SUM({agg_var}) AS {agg_var}"
                with_line = with_line_2
                with_line_2 = wi_2
            elif aggregator.outer_aggregator_name == "AVG":
                wi_2 = f"AVG({agg_var}) AS {agg_var}"
                with_line = with_line_2
                with_line_2 = wi_2
            else:
                ans_ids.add(node.id)
        else:
            ans_ids.add(node.id)

        aggr_dt = aggregator.property.datatype
        if aggregator.property.component_datatype:
            aggr_dt = aggregator.property.component_datatype
        wh = f"{agg_var} {aggregator.property.constraint} {get_entity_value_string(aggregator.property.value, aggr_dt)}"
        return with_line_2, with_line, wh, ans_ids

    def _is_answer_aggregator_answer(self, answer):
        # True if the answer is returning the same thing of an aggregator
        node = self.graph.nodes[answer.node_id]
        for aggr in node.aggregators:
            if (
                answer.name == aggr.property.name
                and answer.aggregator_name == aggr.name
                and answer.outer_aggregator_name == aggr.outer_aggregator_name
                and answer.relation_answer == aggr.relation_aggr
                and answer.component == aggr.property.component
            ):
                return (aggr, node)
        return False

    def _is_list_datatype_answer(self, ans):
        if not (self.classes and self.relations):
            return False
        if not ans.name:
            return False
        if ans.relation_answer:
            relation = self.graph.relations[ans.node_id]
            relation_info = next(
                rel
                for rel in self.relations
                if (
                    rel["domain"] == relation.in_node.name
                    and rel["range"] == relation.out_node.name
                    and rel["label"] == relation.name
                )
                or (
                    rel["domain"] == relation.out_node.name
                    and rel["range"] == relation.in_node.name
                    and rel["label"] == relation.name
                )
            )
            prop = relation_info["properties"][ans.name]
        else:
            prop = self.classes[self.graph.nodes[ans.node_id].name]["properties"][
                ans.name
            ]
        if prop["type"].startswith("LIST"):
            return True
        return False

    def _is_condition_for_unwind(self, ans):
        for node in self.graph.nodes:
            for aggregator in node.aggregators:
                if aggregator.name in ("MIN", "MAX"):
                    return False
                if (
                    aggregator.outer_aggregator_name
                    and aggregator.outer_aggregator_name in ("MIN", "MAX")
                ):
                    return False
        if (
            len(self.graph.answers) == 1
            and self._is_list_datatype_answer(ans)
            and len(self.graph.nodes[0].aggregators) == 0
        ):
            return True
        return False

    def _get_aggregators_with_lines(self):
        with_line = [[], []]
        where_line = ""
        ans_ids_with_line_2 = set()
        ans_rel_ids_with_line_2 = set()
        ans_ids = set()
        ans_rel_ids = set()

        for node in self.graph.nodes:
            for aggregator in node.aggregators:
                if aggregator.name not in ("MAX", "MIN"):
                    wl2, wl, wh, ai2 = self._get_query_aggregator_with_declarations(
                        aggregator, node
                    )
                    with_line[-2].append(wl)
                    with_line[-1].append(wl2)
                    ans_ids_with_line_2.update(ai2)
                    if aggregator.property.value:
                        where_line += f"{wh} AND "
                else:
                    ans_ids.add(node.id)

        for relation in self.graph.relations:
            for aggregator in relation.aggregators:
                if aggregator.name not in ("MAX", "MIN"):
                    wl2, wl, wh, ai2 = self._get_query_aggregator_with_declarations(
                        aggregator, relation, relation_aggr=True
                    )
                    with_line[-2].append(wl)
                    with_line[-1].append(wl2)
                    ans_rel_ids_with_line_2.update(ai2)
                    if aggregator.property.value:
                        where_line += f"{wh} AND "
                else:
                    ans_rel_ids.add(relation.id)

        with_line[0] = ", ".join(with_line[0])
        with_line[1] = ", ".join(with_line[1])

        # Here we put the with for answers that need them
        ans_with_line = []  # this is for nested if it needs additional line
        ans_with_line_2 = []  # this is the default with line

        unwind_line = ""
        for ans in self.graph.answers:
            if self._is_answer_aggregator_answer(ans):
                continue
            elif ans.outer_aggregator_name:
                v_name = f"{self.graph.aggregator_variable_name}{ans.node_id}_{ans.outer_aggregator_name[0].lower()}{ans.aggregator_name[0].lower()}"
                ans_with_line.append(
                    f"{self._get_query_return_declaration(ans, write_outer_aggr=False)} as {v_name}"
                )
                ans_with_line_2.append(
                    f"{ans.outer_aggregator_name}({v_name}) as {v_name}"
                )
                if ans.aggregator_name == "COUNT" and ans.outer_aggregator_name in (
                    "AVG",
                    "SUM",
                ):
                    ans_ids_with_line_2.add(ans.outer_aggregator_target_node_id)
            elif ans.aggregator_name and not ans.outer_aggregator_name:
                gvn = (
                    self.graph.relation_variable_name
                    if ans.relation_answer
                    else self.graph.variable_name
                )
                v_name = f"{ans.aggregator_name[:2].lower()}_{gvn}{ans.node_id}"
                ans_with_line_2.append(
                    f"{self._get_query_return_declaration(ans, write_outer_aggr=False)} as {v_name}"
                )
                if ans.relation_answer:
                    ans_rel_ids_with_line_2.add(ans.node_id)
                else:
                    ans_ids_with_line_2.add(ans.node_id)
            elif self._is_condition_for_unwind(ans):
                unwind_v_name = f"uw_{self.graph.variable_name}{ans.node_id}"
                unwind_line = f"UNWIND {self.graph.variable_name}{ans.node_id}.{ans.name} AS {unwind_v_name}"

        with_line = [i for i in with_line if i != ", "]
        with_line = [i for i in with_line if i != ""]
        if not with_line:
            with_line = [""]

        # put the answer with line in the with lines
        if len(with_line) == 1 and ans_with_line:
            with_line = [""] + with_line

        if ans_with_line_2:
            with_line[-1] += f", {', '.join(ans_with_line_2)}"
            with_line[-1] = with_line[-1].replace(", ,", ",")
        if ans_with_line:
            with_line[-2] += f", {', '.join(ans_with_line)}"
            with_line[-2] = with_line[-2].replace(", ,", ",")

        for i in range(len(with_line)):
            if with_line[i].startswith(", "):
                with_line[i] = with_line[i][2:]

        # NEW
        if with_line[0] != "":
            with_line = [i.removesuffix(", ") for i in with_line]
            where_line = where_line.removesuffix("AND ")
            for ans in self.graph.answers:
                if not ans.aggregator_name:
                    if ans.relation_answer:
                        ans_rel_ids.add(ans.node_id)
                    else:
                        ans_ids.add(ans.node_id)
                elif ans.aggregator_name and not ans.outer_aggregator_name:
                    if ans.relation_answer:
                        ans_rel_ids_with_line_2.add(ans.node_id)
                    else:
                        ans_ids_with_line_2.add(ans.node_id)
            answers_variables = ""
            for i in ans_ids:
                answers_variables += f"{self.graph.variable_name}{i}, "
            for i in ans_rel_ids:
                answers_variables += f"{self.graph.relation_variable_name}{i}, "
            with_line[-1] = answers_variables + with_line[-1]

            if len(with_line) > 1:
                for i in ans_ids_with_line_2:
                    if i not in ans_ids:
                        answers_variables += f"{self.graph.variable_name}{i}, "
                for i in ans_rel_ids_with_line_2:
                    if i not in ans_rel_ids:
                        answers_variables += f"{self.graph.relation_variable_name}{i}, "
                with_line[-2] = answers_variables + with_line[-2]

            with_line = [f"WITH {i}" for i in with_line]

            if where_line:
                where_line = f"WHERE {where_line}"
                if unwind_line:
                    return with_line + [where_line] + [unwind_line]
                return with_line + [where_line]
            else:
                if unwind_line:
                    with_line += [unwind_line]
                return with_line

        if unwind_line:
            return [unwind_line]

        return []

    def _get_query_return_declaration(
        self, answer, write_outer_aggr=True, write_group_by=False
    ):
        # if it is an aggregator copied to answer
        agg_ans = self._is_answer_aggregator_answer(answer)
        if agg_ans:
            if agg_ans[0].name in ("MAX", "MIN"):  # return the property
                line = f"{self.graph.variable_name}{answer.node_id}"
                if answer.name:
                    line += f".{answer.name}"
                    if answer.component and not answer.component == "DATE":
                        line += f".{answer.component}"
                return line
            else:  # return the string that refers to the aggregator
                return f"{self.graph.aggregator_variable_name}{agg_ans[1].id}_{agg_ans[0].property.id}"

        if self._is_condition_for_unwind(answer):
            unwind_v_name = f"DISTINCT uw_{self.graph.variable_name}{answer.node_id}"
            return unwind_v_name

        variable_name = self.graph.variable_name
        if answer.relation_answer:
            variable_name = self.graph.relation_variable_name
        line = f"{variable_name}{answer.node_id}"
        if answer.name:
            line += f".{answer.name}"
            if answer.component and not answer.component == "DATE":
                line += f".{answer.component}"
        if answer.aggregator_name:
            if answer.outer_aggregator_name and write_group_by:
                v_name = f"{self.graph.aggregator_variable_name}{answer.node_id}_{answer.outer_aggregator_name[0].lower()}{answer.aggregator_name[0].lower()}"
                line = f"{answer.outer_aggregator_name}({v_name}) as {v_name}"
            if answer.aggregator_name and write_group_by:
                gvn = (
                    self.graph.relation_variable_name
                    if answer.relation_answer
                    else self.graph.variable_name
                )
                v_name = f"{answer.aggregator_name[:2].lower()}_{gvn}{answer.node_id}"
                line = f"{self._get_query_return_declaration(answer, write_outer_aggr=False, write_group_by=False)} as {v_name}"
            elif answer.outer_aggregator_name and write_outer_aggr:
                v_name = f"{self.graph.aggregator_variable_name}{answer.node_id}_{answer.outer_aggregator_name[0].lower()}{answer.aggregator_name[0].lower()}"
                # line = f"{answer.outer_aggregator_name}({v_name})"
                line = f"{v_name}"
            elif answer.aggregator_name and write_outer_aggr:
                gvn = (
                    self.graph.relation_variable_name
                    if answer.relation_answer
                    else self.graph.variable_name
                )
                v_name = f"{answer.aggregator_name[:2].lower()}_{gvn}{answer.node_id}"
                line = f"{v_name}"
            else:
                if answer.aggregator_name == "COUNT":
                    # if answer.name:
                    #    line = f"size({line})"
                    # else:
                    line = f"COUNT(DISTINCT {line})"
                else:
                    # check if casting
                    if answer.component and not answer.component == "DATE":
                        line = line.removesuffix(f".{answer.component}")
                    line = self._get_casting_enclosure(
                        line, self.graph.nodes[answer.node_id].name, answer.name
                    )
                    if answer.component and not answer.component == "DATE":
                        line += f".{answer.component}"

                    line = f"{answer.aggregator_name}({line})"

        return line

    def _get_return_lines(self, write_group_by=False):
        line = "RETURN "
        for answer in self.graph.answers:
            line += f"{self._get_query_return_declaration(answer, write_group_by=write_group_by)}, "
        line = line.removesuffix(", ")
        return [line]

    def _get_aggregators_orderby_statement_line(self, node, aggregator):
        ord_line = ""
        limit_line = ""
        prop_name = aggregator.property.name
        if aggregator.relation_aggr:
            var_clause = f"{self.graph.relation_variable_name}{node.id}.{prop_name}"
        else:
            var_clause = f"{self.graph.variable_name}{node.id}.{prop_name}"
        var_clause = self._get_casting_enclosure(var_clause, node.name, prop_name)
        if (
            aggregator.property.component
            and not aggregator.property.component == "DATE"
        ):
            var_clause += f".{aggregator.property.component}"
        aggr_name = aggregator.name
        if aggregator.outer_aggregator_name and aggregator.outer_aggregator_name in (
            "MAX",
            "MIN",
        ):
            aggr_name = aggregator.outer_aggregator_name
            if aggregator.relation_aggr:
                var_clause = f"{self.graph.aggregator_relation_variable_name}{node.id}_{aggregator.property.id}"
            else:
                var_clause = f"{self.graph.aggregator_variable_name}{node.id}_{aggregator.property.id}"
        if aggr_name == "MAX":
            ord_line += f"{var_clause} DESC, "
        if aggr_name == "MIN":
            ord_line += f"{var_clause} ASC, "

        if aggr_name in ("MIN", "MAX"):
            if aggregator.limit_number:
                limit_line = f"LIMIT {aggregator.limit_number}"
                if aggregator.limit_number == -1:
                    limit_line = ""
        return ord_line, limit_line

    def _get_aggregators_orderby_lines(self):
        ord_line = ""
        limit_line = "LIMIT 1"
        has_limit_minus_1 = False
        for node in self.graph.nodes:
            for aggregator in node.aggregators:
                ol, ll = self._get_aggregators_orderby_statement_line(node, aggregator)
                ord_line += ol
                if ll:
                    limit_line = (
                        ll  # TODO This assumes there is only one limit in query
                    )
                if aggregator.limit_number == -1:
                    has_limit_minus_1 = True

        for relation in self.graph.relations:
            for aggregator in relation.aggregators:
                ol, ll = self._get_aggregators_orderby_statement_line(
                    relation, aggregator
                )
                ord_line += ol
                if ll:
                    limit_line = ll
                if aggregator.limit_number == -1:
                    has_limit_minus_1 = True

        if ord_line:
            ord_line = f"ORDER BY {ord_line.removesuffix(', ')}"
            if has_limit_minus_1:
                return [ord_line]
            return [ord_line, limit_line]
        return []

    def _get_return_limit_lines(self):
        if self.graph.limit_return and self.graph.limit_return > 0:
            return [f"LIMIT {self.graph.limit_return}"]
        return []

    def _remove_last_with_query_line(self, query_lines):
        for i in range(len(query_lines) - 1, -1, -1):
            if query_lines[i].startswith("WITH"):
                del query_lines[i]
                break

        return query_lines

    def get_graph_query_lines(self, graph):
        self.graph = graph
        query_lines = []

        query_lines += self._get_match_lines()
        query_lines += self._get_avoid_duplicate_nodes_lines()
        query_lines += self._get_aggregators_with_lines()

        has_group_by = False
        for a in graph.answers:
            if a.group_by:
                has_group_by = True

        if has_group_by:
            query_lines = self._remove_last_with_query_line(query_lines)
            query_lines += self._get_return_lines(write_group_by=True)
        else:
            query_lines += self._get_return_lines()
        query_lines += self._get_aggregators_orderby_lines()
        if not query_lines[-1].startswith("LIMIT"):
            query_lines += self._get_return_limit_lines()

        return query_lines

    def write_query(self):
        graph_lines = self.get_graph_query_lines(self.query.graph)
        return "\n".join(graph_lines).strip()

    def _mlic_are_props_equal(self, n1, n2):
        if len(n1.properties) != len(n2.properties):
            return False
        for p in n1.properties:
            found = False
            for i in n2.properties:
                if (
                    p.name == i.name
                    and p.value == i.value
                    and p.constraint == i.constraint
                    and p.component == i.component
                    and p.negation == i.negation
                ):
                    found = True
            if not found:
                return False
        return True

    def _mlic_are_rels_equal(self, node_forw_rel, node, r, r_node):
        node_opp = get_opposite_relation_node(node_forw_rel, node)
        r_node_opp = get_opposite_relation_node(r, r_node)
        return (
            node_forw_rel.name == r.name
            and node.name == r_node.name
            and node_opp.name == r_node_opp.name
        )

    def _mlic_check_forward_rel(
        self, node, from_relation, equal_nodes, mlic_proto_nl, force_rel=None
    ):
        # we check one relation forward, (not the one from_relation)
        if len(node.relations) > 1:
            node_forw_rel = node.relations[0]
            if node_forw_rel == from_relation:
                node_forw_rel = node.relations[1]
            if force_rel:
                node_forw_rel = force_rel
            eq_nodes = []
            for i in equal_nodes:
                n = i[0]
                r_f = i[1]
                for r in n.relations:
                    if r != r_f:
                        if self._mlic_are_rels_equal(node_forw_rel, node, r, n):
                            n_o = get_opposite_relation_node(r, n)
                            eq_nodes.append((n_o, r))
            equal_nodes = eq_nodes

            rel_snippet = self._get_relation_snippet_proto_nl(node_forw_rel, node.id)
            if node_forw_rel.multi_rel:
                if not node_forw_rel.multi_rel_names:
                    rel_snippet = self.nlprov.STACKED_MULTI_REL_EMPTY_SNIPPET
                else:
                    rel_snippet = f"{rel_snippet} {self.nlprov.STACKED_MULTI_REL_CONJUNCTION} {self._get_stacked_relation_snippet_proto_nl(node_forw_rel, node.id)}"

            dest_node = get_opposite_relation_node(node_forw_rel, node)
            node_snippet = self._get_node_snippet_proto_nl(dest_node)
            mlic_proto_nl += (
                f"{self.nlprov.PROTO_NL_REL_INTRO} {rel_snippet} {node_snippet} "
            )

            # now check if node if properties of rel node are disambiguating
            if dest_node.properties:
                eq_nodes = []
                for n, r in equal_nodes:
                    if self._mlic_are_props_equal(dest_node, n):
                        eq_nodes.append((n, r))
                equal_nodes = eq_nodes
        else:
            dest_node = node
            node_forw_rel = from_relation

        return mlic_proto_nl, equal_nodes, dest_node, node_forw_rel

    def _get_minimum_local_identifying_context_proto_nl(self, node, from_relation):
        # get the proto-nl that disambiguate a node from others of the same class type
        # we disambiguate only up to 3 hops forward and one backward
        mlic_proto_nl = ""
        equal_nodes = []
        for n in self.graph.nodes:
            if node.id != n.id and node.name == n.name:
                equal_nodes.append(n)
        if not equal_nodes:
            return mlic_proto_nl

        mlic_proto_nl += f"{self.nlprov.PROTO_NL_MLIC} "
        # First we check properties of node
        if node.properties:
            eq_nodes = []
            for n in equal_nodes:
                if self._mlic_are_props_equal(node, n):
                    eq_nodes.append((n, None))
            equal_nodes = eq_nodes
            mlic_proto_nl += f" {self.nlprov.CLASS_TO_PROPERTIES} "
            mlic_proto_nl += self._get_properties_snippets_nl(node.properties, node)
        else:
            equal_nodes = [(i, None) for i in equal_nodes]
        if not equal_nodes:
            return mlic_proto_nl

        mlic_proto_nl, equal_nodes, node_opp, from_relation_opp = (
            self._mlic_check_forward_rel(
                node, from_relation, equal_nodes, mlic_proto_nl
            )
        )
        if not equal_nodes:
            return mlic_proto_nl
        mlic_proto_nl, equal_nodes, node_opp, from_relation_opp = (
            self._mlic_check_forward_rel(
                node_opp, from_relation_opp, equal_nodes, mlic_proto_nl
            )
        )
        if not equal_nodes:
            return mlic_proto_nl
        mlic_proto_nl, equal_nodes, node_opp, from_relation_opp = (
            self._mlic_check_forward_rel(
                node_opp, from_relation_opp, equal_nodes, mlic_proto_nl
            )
        )

        # We do one backward
        if not equal_nodes:
            return mlic_proto_nl
        mlic_proto_nl += (
            f" {self.nlprov.PROTO_NL_MLIC_CONJUNCTION} {self.nlprov.PROTO_NL_MLIC} "
        )
        mlic_proto_nl, equal_nodes, node_opp, from_relation_opp = (
            self._mlic_check_forward_rel(
                node,
                from_relation,
                equal_nodes,
                mlic_proto_nl,
                force_rel=from_relation,
            )
        )

        return mlic_proto_nl

    def _has_question_limit(self):
        for node in self.graph.nodes:
            for aggregator in node.aggregators:
                if aggregator.name in (
                    "MIN",
                    "MAX",
                ) or aggregator.outer_aggregator_name in ("MIN", "MAX"):
                    if aggregator.limit_number != -1:
                        return True
        return False

    def _has_only_aggregator_answer(self):
        has_aggr_ans = False
        has_non_aggr_ans = False
        for answer in self.graph.answers:
            if answer.aggregator_name:
                has_aggr_ans = True
            else:
                has_non_aggr_ans = True
        if has_aggr_ans and not has_non_aggr_ans:
            return True
        return False

    def _get_limit_return_proto_nl(self, graph):
        nl = ""
        if not graph.limit_return:
            return nl
        for node in graph.nodes:
            for aggregator in node.aggregators:
                if aggregator.name in ("MIN", "MAX"):
                    return nl
                if (
                    aggregator.outer_aggregator_name
                    and aggregator.outer_aggregator_name in ("MIN", "MAX")
                ):
                    return nl

        for relation in graph.relations:
            for aggregator in relation.aggregators:
                if aggregator.name in ("MIN", "MAX"):
                    return nl
                if (
                    aggregator.outer_aggregator_name
                    and aggregator.outer_aggregator_name in ("MIN", "MAX")
                ):
                    return nl

        nl = f"{self.nlprov.LIMIT_INTRO} {graph.limit_return}{self.nlprov.COMMA} "
        return nl

    def _get_question_snippet_proto_nl(self):
        # answers of node 0
        answers = [
            a for a in self.graph.answers if a.node_id == 0 and not a.relation_answer
        ]

        def sort_key(answer):
            # order first not aggregated, then aggregated, then not property name
            has_name = answer.name is not None
            has_aggregator = answer.aggregator_name is not None

            if has_name and not has_aggregator:
                return 0
            elif has_name and has_aggregator:
                return 1
            elif not has_name and has_aggregator:
                return 2
            else:
                return 3

        answers = sorted(answers, key=sort_key)

        question = ""
        has_count_aggr_answer_whole_node = False
        for answer in answers:
            count_agg_nl_1 = ""
            count_agg_nl_2 = ""
            if answer.aggregator_name:
                if answer.outer_aggregator_name:
                    q_nl = self.nlprov.get_opening_question_snippet_nested_aggr(
                        answer.outer_aggregator_name, answer.aggregator_name
                    )
                else:
                    q_nl = self.nlprov.get_opening_question_snippet(
                        answer.aggregator_name
                    )
                if answer.aggregator_name == "COUNT" and answer.name:
                    count_agg_nl_1 = f" {self.nlprov.QUESTION_COUNT_AGGR_PROP_BEFORE}"
                    count_agg_nl_2 = f" {self.nlprov.QUESTION_COUNT_AGGR_PROP_AFTER}"
                    q_nl += count_agg_nl_1
                if answer.aggregator_name == "COUNT" and not answer.name:
                    has_count_aggr_answer_whole_node = True
            else:
                if answer.group_by:
                    q_nl = f"{self.nlprov.QUESTION_INTRO_GROUPED} {self.nlprov.get_property_nl(answer.name, self.graph.nodes[0])} {self.nlprov.QUESTION_GENERAL}"
                else:
                    q_nl = self.nlprov.QUESTION_GENERAL
            if answer.name:
                if answer.component and not answer.component == "DATE":
                    q_nl += f" {self.nlprov.get_component_nl(answer.component)} {self.nlprov.COMPONENT_TO_PROPERTY}"
                q_nl += f" {self.nlprov.get_property_nl(answer.name, self.graph.nodes[0])}{count_agg_nl_2} {self.nlprov.QUESTION_TO_NODE}"
            q_nl += f"{self.nlprov.COMMA} {self.nlprov.QUESTION_CONJUNCTION} "
            question += q_nl

        question = question.removesuffix(f", {self.nlprov.QUESTION_CONJUNCTION} ")
        if question:
            if has_count_aggr_answer_whole_node:
                question += f" {self.nlprov.QUESTION_COUNT_AGGR_WHOLE_END_CONJUNCTION} "
            else:
                if self._has_question_limit() or self._has_only_aggregator_answer():
                    question += f" {self.nlprov.QUESTION_END_CONJUNCTION_WITH_LIMIT} "
                else:
                    question += f" {self.nlprov.QUESTION_END_CONJUNCTION} "
        else:
            question += " "
        return question

    def _get_target_subref(self, node):
        nl = self.nlprov.get_node_class_nl(node.name)
        return f"{self.nlprov.TARGET_SUBREF_NL} {nl}"

    def _get_aggregators_snippets_nl(self, aggregators, node):
        nl = ""
        for aggregator in aggregators:
            agg_nl = self.nlprov.get_aggregator_snippet(
                aggregator.name, aggregator.limit_number
            )
            if aggregator.outer_aggregator_name:
                out_agg_nl = self.nlprov.get_aggregator_snippet(
                    aggregator.outer_aggregator_name, aggregator.limit_number
                )
                agg_nl = f"{out_agg_nl} {self.nlprov.AGG_NESTED_CONJUNCTION} {agg_nl}"
            if aggregator.name == "COUNT" and not aggregator.property.name:
                prop_name = self.nlprov.get_node_class_nl(node.name)
                if node.relations:
                    mlic = self._get_minimum_local_identifying_context_proto_nl(
                        node, node.relations[0]  # TODO put actual from_relation
                    )
                    if mlic:
                        prop_name += f" {self.nlprov.OPEN_PARENTHESIS}{mlic}{self.nlprov.CLOSED_PARENTHESIS}"
            else:
                prop_name = self.nlprov.get_property_nl(aggregator.property.name, node)
                if (
                    aggregator.property.component
                    and not aggregator.property.component == "DATE"
                ):
                    prop_name = f"{self.nlprov.get_component_nl(aggregator.property.component)} {self.nlprov.COMPONENT_TO_PROPERTY} {prop_name}"
                if aggregator.name == "COUNT":
                    prop_name = f"{self.nlprov.AGG_COUNT_MIDDLE_NODE_PROP} {self.nlprov.get_node_class_nl(node.name)} {prop_name}"
            if (
                aggregator.outer_aggregator_name
                and aggregator.outer_aggregator_name in ("MIN", "MAX")
                and not aggregator.property.value
            ):
                nl += f"{agg_nl} {prop_name}"
            else:
                nl += f"{agg_nl} {prop_name}"
                if aggregator.name not in ("MAX", "MIN"):
                    constr_nl = self.nlprov.get_constraint_snippet(
                        aggregator.property.constraint
                    )
                    if (
                        aggregator.property.component
                        and not aggregator.property.component == "DATE"
                    ):
                        value_nl = self.nlprov.get_component_value_nl(
                            aggregator.property.value, aggregator.property.component
                        )
                    else:
                        value_nl = self.nlprov.get_value_nl(aggregator.property.value)
                    nl += (
                        f" {self.nlprov.PROPERTY_TO_CONSTRAINT} {constr_nl} {value_nl}"
                    )
            nl += f" {self.nlprov.PROPERTY_CONJUNCTION} "
        nl = nl.removesuffix(f" {self.nlprov.PROPERTY_CONJUNCTION} ")
        return nl

    def _get_aggregators_relations_snippets_nl(
        self, aggregators, relation, from_node_id
    ):
        nl = ""
        for aggregator in aggregators:
            agg_nl = self.nlprov.get_aggregator_snippet(
                aggregator.name, aggregator.limit_number
            )
            if aggregator.outer_aggregator_name:
                out_agg_nl = self.nlprov.get_aggregator_snippet(
                    aggregator.outer_aggregator_name, aggregator.limit_number
                )
                agg_nl = f"{out_agg_nl} {self.nlprov.AGG_NESTED_CONJUNCTION} {agg_nl}"
            if aggregator.name == "COUNT" and not aggregator.property.name:
                rel_snippet = self._get_relation_snippet_proto_nl(
                    relation, from_node_id, write_props=False
                )
                prop_name = (
                    f"'{rel_snippet}' {self.nlprov.MIDDLE_REL_QUESTION_COUNT_CLOSURE}"
                )
            else:
                prop_name = self.nlprov.get_relation_property_nl(
                    aggregator.property.name, relation
                )
                if (
                    aggregator.property.component
                    and not aggregator.property.component == "DATE"
                ):
                    prop_name = f"{self.nlprov.get_component_nl(aggregator.property.component)} {self.nlprov.COMPONENT_TO_PROPERTY} {prop_name}"
                if aggregator.name == "COUNT":
                    prop_name = f"{self.nlprov.AGG_COUNT_MIDDLE_NODE_PROP} '{self._get_relation_snippet_proto_nl(relation, from_node_id, write_props=False)}' {self.nlprov.MIDDLE_REL_QUESTION_COUNT_CLOSURE} {prop_name}"
            if (
                aggregator.outer_aggregator_name
                and aggregator.outer_aggregator_name in ("MIN", "MAX")
                and not aggregator.property.value
            ):
                nl += f"{agg_nl} {prop_name}"
            else:
                nl += f"{agg_nl} {prop_name}"
                if aggregator.name not in ("MAX", "MIN"):
                    constr_nl = self.nlprov.get_constraint_snippet(
                        aggregator.property.constraint
                    )
                    if (
                        aggregator.property.component
                        and not aggregator.property.component == "DATE"
                    ):
                        value_nl = self.nlprov.get_component_value_nl(
                            aggregator.property.value, aggregator.property.component
                        )
                    else:
                        value_nl = self.nlprov.get_value_nl(aggregator.property.value)
                    nl += (
                        f" {self.nlprov.PROPERTY_TO_CONSTRAINT} {constr_nl} {value_nl}"
                    )
            nl += f" {self.nlprov.PROPERTY_CONJUNCTION} "
        nl = nl.removesuffix(f" {self.nlprov.PROPERTY_CONJUNCTION} ")
        return nl

    def _get_properties_snippets_nl(self, properties, node, is_relation=False):
        and_nls = []
        or_nls = []
        for property in properties:
            nl = ""
            if property.component and not property.component == "DATE":
                nl += f"{self.nlprov.get_component_nl(property.component)} {self.nlprov.COMPONENT_TO_PROPERTY} "
            if is_relation:
                prop_name = self.nlprov.get_relation_property_nl(property.name, node)
            else:
                prop_name = self.nlprov.get_property_nl(property.name, node)
            nl += f"{prop_name}"
            constr_nl = self.nlprov.get_constraint_snippet(property.constraint)
            if property.component and not property.component == "DATE":
                value_nl = self.nlprov.get_component_value_nl(
                    property.value, property.component
                )
            else:
                value_nl = self.nlprov.get_value_nl(property.value)
            if property.constraint in CONSTRAINT_STRING_MATCHING:
                value_nl = f"{self.nlprov.CONSTR_STRING_MATCH_ENCLOSING}{value_nl}{self.nlprov.CONSTR_STRING_MATCH_ENCLOSING}"
            negation_nl = (
                f" {self.nlprov.PROPERTY_TO_CONSTRAINT_NEGATION}"
                if property.negation
                else ""
            )
            if property.is_null:
                value_nl = (
                    self.nlprov.CONSTR_IS_NOT_NULL
                    if property.negation
                    else self.nlprov.CONSTR_IS_NULL
                )
                nl += f" {self.nlprov.PROPERTY_TO_CONSTRAINT} {value_nl}"
            else:
                nl += f" {self.nlprov.PROPERTY_TO_CONSTRAINT}{negation_nl} {constr_nl} {value_nl}"
            if property.or_disjunction:
                or_nls.append(nl)
            else:
                and_nls.append(nl)

        separator = f" {self.nlprov.PROPERTY_CONJUNCTION} "
        and_nls = separator.join(and_nls)
        or_nls = separator.join(or_nls)
        if and_nls and or_nls:
            nl = f"{and_nls} {self.nlprov.PROPERTY_OR_DISJUNCTION} {or_nls}"
        elif and_nls:
            nl = and_nls
        elif or_nls:
            nl = or_nls
        else:
            nl = ""
        return nl

    def _split_is_name_properties(self, properties, node_class):
        props = []
        name_props = []
        for p in properties:
            if p.or_disjunction:  # do not split if there is an or_disjunction property
                return properties, []
            if (
                p.constraint == "="
                and not p.negation
                and self.nlprov.is_name_property(node_class, p.name)
            ):
                name_props.append(p)
            else:
                props.append(p)
        return props, name_props

    def _get_node_snippet_proto_nl(self, node, include_any=True, truncate_props=False):
        properties, is_name_props = self._split_is_name_properties(
            node.properties, node.name
        )

        if is_name_props:  # name of property substitute class name
            # TODO we assume there can be only one is_name prop per node
            nl = self.nlprov.get_value_nl(is_name_props[0].value)
        else:
            nl = self.nlprov.get_node_class_nl(node.name)

        if truncate_props:
            return nl

        if include_any and not node.properties and not node.aggregators:
            nl = f"{self.nlprov.PROTO_NL_TO_UNCONSTRAINED_NODE} {nl}"

        if node.aggregators or properties:
            nl += f" {self.nlprov.CLASS_TO_PROPERTIES} "

        nl += self._get_aggregators_snippets_nl(node.aggregators, node)
        if node.aggregators and properties:
            nl += f" {self.nlprov.PROTO_NL_PROPERTY_AGGREGATOR_CONJUNCTION} "
        nl += self._get_properties_snippets_nl(properties, node)

        return nl

    def _get_stacked_relation_snippet_proto_nl(self, relation, from_node_id):
        rel_class_nls = []
        # relation info and rel info to ensure the proto nl rel is written from the correct direction
        relation_info = next(
            rel
            for rel in self.relations
            if (
                rel["domain"] == relation.in_node.name
                and rel["range"] == relation.out_node.name
                and rel["label"] == relation.name
            )
            or (
                rel["domain"] == relation.out_node.name
                and rel["range"] == relation.in_node.name
                and rel["label"] == relation.name
            )
        )
        for rel_name in relation.multi_rel_names:
            rel_info = next(
                rel
                for rel in self.relations
                if (
                    rel["domain"] == relation.in_node.name
                    and rel["range"] == relation.out_node.name
                    and rel["label"] == rel_name
                )
                or (
                    rel["domain"] == relation.out_node.name
                    and rel["range"] == relation.in_node.name
                    and rel["label"] == rel_name
                )
            )
            if rel_info["domain"] == relation_info["domain"]:
                in_node_id = relation.in_node.id
            else:
                in_node_id = relation.out_node.id

            rel_class_nls.append(
                self.nlprov.get_relation_class_nl(
                    rel_name,
                    relation.in_node.name,
                    relation.out_node.name,
                    in_node_id == from_node_id,
                )
            )

        separator = f" {self.nlprov.STACKED_MULTI_REL_CONJUNCTION} "
        return separator.join(rel_class_nls)

    def _get_hop_relation_snippet_proto_nl(self, relation, from_node_id):
        nl = ""
        if relation.name:
            name = self.nlprov.get_relation_class_nl(
                relation.name,
                relation.in_node.name,
                relation.out_node.name,
                relation.in_node.id == from_node_id,
            )
            nl = f"{name} "
        nl = f"{nl}{self.nlprov.HOP_RELATION_INTRO} {relation.hop_min}"
        if relation.hop_max:
            nl += f" {self.nlprov.HOP_RELATION_TO_MAX_HOP} {relation.hop_max}"
        nl += f" {self.nlprov.HOP_RELATION_OUTRO}"
        return nl

    def _get_relation_snippet_proto_nl(self, relation, from_node_id, write_props=True):
        if relation.hop_min:
            nl = self._get_hop_relation_snippet_proto_nl(relation, from_node_id)
        else:
            nl = self.nlprov.get_relation_class_nl(
                relation.name,
                relation.in_node.name,
                relation.out_node.name,
                relation.in_node.id == from_node_id,
            )
        if not write_props:
            return nl

        if relation.properties or relation.aggregators:
            nl += f" {self.nlprov.RELATION_CLASS_TO_PROPERTIES} "
        if relation.aggregators:
            nl += self._get_aggregators_relations_snippets_nl(
                relation.aggregators, relation, from_node_id
            )
        if relation.aggregators and relation.properties:
            nl += f" {self.nlprov.PROTO_NL_PROPERTY_AGGREGATOR_CONJUNCTION} "
        nl += self._get_properties_snippets_nl(
            relation.properties, relation, is_relation=True
        )
        if relation.properties or relation.aggregators:
            nl += f" {self.nlprov.RELATION_PROPERTIES_TO_EXIT} "
        return nl

    def _get_loop_relation_snippet_proto_nl(self, loop_rel, from_node_id):
        rel_nl = self._get_relation_snippet_proto_nl(loop_rel, from_node_id)
        snippet = f"{self.nlprov.LOOP_RELATION_INTRO} {rel_nl}"
        return snippet

    def _get_relation_answer_snippet_proto_nl(self, relation, answers, from_node_id):
        nl = ""
        suffix = f" {self.nlprov.MIDDLE_REL_QUESTION_CLAUSE_CONJUNCTION} "
        for a in answers:
            if a.relation_answer and a.node_id == relation.id:
                mrqi = self.nlprov.MIDDLE_REL_QUESTION_INTRO
                if self._has_question_limit() or self._has_only_aggregator_answer():
                    mrqi = self.nlprov.MIDDLE_REL_QUESTION_INTRO_WITH_LIMIT
                nl += f" {mrqi} "
                if a.outer_aggregator_name:
                    nl += f"{self.nlprov.get_middle_rel_question_outer_aggregator_snippet(a.outer_aggregator_name, a.aggregator_name)} "
                elif a.aggregator_name:
                    nl += f"{self.nlprov.get_middle_rel_question_aggregator_snippet(a.aggregator_name)} "
                if a.aggregator_name == "COUNT":
                    rel_snippet = self._get_relation_snippet_proto_nl(
                        relation, from_node_id, write_props=False
                    )
                    nl += f"'{rel_snippet}' {self.nlprov.MIDDLE_REL_QUESTION_COUNT_CLOSURE}"
                    if a.outer_aggregator_name and a.outer_aggregator_name in (
                        "SUM",
                        "AVG",
                    ):
                        nl += f" {self.nlprov.QUESTION_COUNT_SUM_AVG_PER} {self.nlprov.get_node_class_nl(self.graph.nodes[a.outer_aggregator_target_node_id].name)}"
                if a.name:
                    if a.group_by:
                        nl += f" {self.nlprov.MIDDLE_REL_QUESTION_GROUPED_BY}"
                    else:
                        nl += f" {self.nlprov.MIDDLE_REL_QUESTION_INTRO_TO_PROP}"
                    if a.name and a.aggregator_name == "COUNT":
                        nl += f" {self.nlprov.MIDDLE_NODE_QUESTION_COUNT_AGGR_PROP_CONJUNCTION}"
                    nl += f" {self.nlprov.get_relation_property_nl(a.name, relation)}"
                nl += suffix
        if nl:
            nl = nl.removesuffix(suffix)
            nl = f" {self.nlprov.OPEN_PARENTHESIS}{nl}{self.nlprov.CLOSED_PARENTHESIS} "
        return nl

    def _get_node_answer_snippet_proto_nl(self, node):
        answers = [
            i
            for i in self.graph.answers
            if i.node_id == node.id and not i.relation_answer
        ]
        if not answers:
            return ""
        mnqi = self.nlprov.MIDDLE_NODE_QUESTION_INTRO
        if self._has_question_limit() or self._has_only_aggregator_answer():
            mnqi = self.nlprov.MIDDLE_NODE_QUESTION_INTRO_WITH_LIMIT
        nl = f" {self.nlprov.OPEN_PARENTHESIS}{mnqi} "
        suffix = f" {self.nlprov.MIDDLE_NODE_QUESTION_CLAUSE_CONJUNCTION} "
        for answer in answers:
            if answer.outer_aggregator_name:
                nl += f"{self.nlprov.get_middle_node_question_outer_aggregator_snippet(answer.outer_aggregator_name, answer.aggregator_name)} "
            elif answer.aggregator_name:
                nl += f"{self.nlprov.get_middle_node_question_aggregator_snippet(answer.aggregator_name)} "
            if answer.group_by:
                nl += self.nlprov.MIDDLE_NODE_QUESTION_GROUPED_BY
            else:
                nl += self.nlprov.MIDDLE_NODE_QUESTION_INTRO_TO_PROP
            nl += f" {self.nlprov.get_node_class_nl(node.name)}"
            if answer.aggregator_name == "COUNT" and answer.outer_aggregator_name in (
                "SUM",
                "AVG",
            ):
                nl += f" {self.nlprov.QUESTION_COUNT_SUM_AVG_PER} {self.nlprov.get_node_class_nl(self.graph.nodes[answer.outer_aggregator_target_node_id].name)}"
            if answer.name:
                if answer.name and answer.aggregator_name == "COUNT":
                    nl += f" {self.nlprov.MIDDLE_NODE_QUESTION_COUNT_AGGR_PROP_CONJUNCTION}"
                nl += f" {self.nlprov.get_property_nl(answer.name, node)}"
            if answer.component and not answer.component == "DATE":
                nl += f" {self.nlprov.get_component_nl(answer.component)}"
            nl += suffix
        nl = nl.removesuffix(suffix)
        nl += self.nlprov.CLOSED_PARENTHESIS
        return nl

    def _get_recursive_proto_nls(self, node, answers, from_relation=None):
        lines = []
        for relation in node.relations:
            if relation == from_relation:
                continue
            rel_snippet = self._get_relation_snippet_proto_nl(relation, node.id)
            rel_ans_snippet = self._get_relation_answer_snippet_proto_nl(
                relation, answers, node.id
            )
            if rel_ans_snippet:
                rel_snippet = f"{rel_snippet} {rel_ans_snippet}"

            if relation.multi_rel:
                if not relation.multi_rel_names:
                    rel_snippet = self.nlprov.STACKED_MULTI_REL_EMPTY_SNIPPET
                else:
                    rel_snippet = f"{rel_snippet} {self.nlprov.STACKED_MULTI_REL_CONJUNCTION} {self._get_stacked_relation_snippet_proto_nl(relation, node.id)}"

            dest_node = get_opposite_relation_node(relation, node)

            if self.graph.loop_relation and set(
                [
                    self.graph.loop_relation.in_node.id,
                    self.graph.loop_relation.out_node.id,
                ]
            ) == set([node.id, dest_node.id]):
                rel_snippet = f"{rel_snippet} {self._get_loop_relation_snippet_proto_nl(self.graph.loop_relation, node.id)}"

            dest_node_answer_snippet = self._get_node_answer_snippet_proto_nl(dest_node)
            node_snippet = self._get_node_snippet_proto_nl(dest_node)

            if relation.optional_match:
                dest_node_answer_snippet = ""
                rel_snippet = f"{self.nlprov.OPTIONAL_MATCH_INTRO} {self._get_node_snippet_proto_nl(dest_node, truncate_props=True)} {self.nlprov.OPTIONAL_MATCH_INTRO_2} {rel_snippet}"
            proto_nl_snippet = f"{self.nlprov.PROTO_NL_SECOND_CHAIN_REL_INTRO if lines else self.nlprov.PROTO_NL_REL_INTRO} "
            proto_nl_snippet += (
                f"{rel_snippet} {node_snippet}{dest_node_answer_snippet}"
            )
            dest_node_lines = self._get_recursive_proto_nls(
                dest_node, answers, from_relation=relation
            )
            new_lines = [f"{proto_nl_snippet} {i}" for i in dest_node_lines]
            if not new_lines:
                new_lines = [proto_nl_snippet]
            lines += new_lines

        if (
            from_relation and len(lines) > 1
        ):  # if it is not from answer node, combine the lines. It used to be we wanted to return the different lines for each relation, now we combine with this change
            conjunction = f"{self.nlprov.PROTO_NL_NLS_SAME_NODE_INNER_CONJUNCTION} {self._get_node_snippet_proto_nl(node, include_any=False, truncate_props=True)}"
            mlic = self._get_minimum_local_identifying_context_proto_nl(
                node, from_relation
            )
            if mlic:
                conjunction += f" {self.nlprov.OPEN_PARENTHESIS}{mlic}{self.nlprov.CLOSED_PARENTHESIS}"
            nl = lines[0]
            for i in lines[1:]:
                nl = f"{nl} {conjunction} {i}"
            lines = [nl]

        return lines

    def get_graph_proto_nl(self, graph):
        self.graph = graph
        node = graph.root_node

        nl = self._get_question_snippet_proto_nl()

        lnl = self._get_limit_return_proto_nl(graph)
        nl = lnl + nl

        nl += self._get_node_snippet_proto_nl(node, include_any=False)
        chains = self._get_recursive_proto_nls(node, graph.answers)

        if not chains:
            return nl

        chain_0 = chains[0]
        if chain_0.startswith(self.nlprov.PROTO_NL_REL_INTRO):
            index = len(self.nlprov.PROTO_NL_REL_INTRO)
            chain_0 = chain_0[index:]

        nl = f"{nl} {self.nlprov.PROTO_NL_NLS_CONJUNCTION} {chain_0}"
        for chain in chains[1:]:
            # target_subref = self._get_target_subref(node)
            target_subref = ""
            if chain.startswith(self.nlprov.PROTO_NL_SECOND_CHAIN_REL_INTRO):
                index = len(self.nlprov.PROTO_NL_SECOND_CHAIN_REL_INTRO)
                chain = chain[index:]
            chain = f"{target_subref} {chain}"
            nl = f"{nl} {self.nlprov.PROTO_NL_NLS_CONJUNCTION_CHAINS} {chain.strip()}"

        return nl

    def write_proto_nl(self):
        graph_proto_nl = self.get_graph_proto_nl(self.graph)
        return graph_proto_nl


class CypherSingleQueryWriter(CypherBaseGraphWriter):
    def __init__(self, query: SingleQuery, classes=None, relations=None):
        self.query = query
        self.nlprov = BaseCypherNLProvider()
        self.graph = self.query.graph
        self.classes = classes
        self.relations = relations


class CypherUnionQueryWriter:
    def __init__(self, query: UnionQuery, classes=None, relations=None):
        self.query = query
        self.nlprov = BaseCypherNLProvider()
        self.indent = "  "
        self.graph = None
        self.classes = classes
        self.relations = relations

    def _get_outside_return_lines(self):
        self.graph = self.query.return_graph

        re_line = "RETURN "
        base_writer = CypherBaseGraphWriter(
            self.query.return_graph, classes=self.classes, relations=self.relations
        )

        rtg_answers = self.query.return_graph.answers
        self.query.return_graph.answers = self.graph.answers
        self.query.return_graph.answers = rtg_answers
        wh_lines = base_writer._get_aggregators_with_lines()
        if wh_lines:
            wh_lines = [line.replace("MATCH", "MATCH DISTINCT") for line in wh_lines]
            wh_line = "\n".join(wh_lines)
        else:
            wh_line = "WITH DISTINCT "
            answers_ids = {answer.node_id for answer in self.graph.answers}
            wh_line += ", ".join(
                [f"{self.graph.variable_name}{i}" for i in answers_ids]
            )

        for answer in self.graph.answers:
            re_line += f"{base_writer._get_query_return_declaration(answer)}, "
        re_line = re_line.removesuffix(", ")
        return [wh_line, re_line]

    def get_graph_query_lines(self, query):
        query_lines = ["CALL () {"]
        for gr in self.query.graphs:
            base_writer = CypherBaseGraphWriter(
                gr, classes=self.classes, relations=self.relations
            )
            base_writer.nlprov = self.nlprov
            query_lines += [
                self.indent + i for i in base_writer.get_graph_query_lines(gr)
            ]
            query_lines.append(f"{self.indent}UNION")
        query_lines[-1] = "}"

        query_lines += self._get_outside_return_lines()

        return query_lines

    def write_query(self):
        graph_lines = self.get_graph_query_lines(self.query)
        return "\n".join(graph_lines)

    def _get_proto_nl_node_question(self, node_id, writer):
        answers = self.graph.answers
        # self.graph.answers = [self.graph.answers[node_id]]
        # self.graph.answers[0].node_id = 0
        question = writer._get_question_snippet_proto_nl()
        question += f"{self.nlprov.get_node_class_nl(self.graph.nodes[node_id].name)}"
        self.graph.answers[0].node_id = node_id
        self.graph.answers = answers
        return question

    def write_proto_nl(self):
        base_writer = CypherBaseGraphWriter(
            self.query.return_graph, classes=self.classes, relations=self.relations
        )
        base_writer.nlprov = self.nlprov

        self.graph = self.query.return_graph
        nl = self._get_proto_nl_node_question(0, base_writer)
        answers_ids = {
            answer.node_id for answer in self.graph.answers if answer.node_id != 0
        }
        for i in answers_ids:
            nl += f"{self.nlprov.COMMA} {self.nlprov.UNION_QUERY_QUESTION_CONJUNCTION} {self._get_proto_nl_node_question(i, base_writer)}{self.nlprov.COMMA}"

        nl += f" {self.nlprov.UNION_QUERY_EITHER_NODES}"
        for gr in self.query.graphs:
            answers = gr.answers
            gr.answers = []
            nl += f"{base_writer.get_graph_proto_nl(gr)} {self.nlprov.UNION_QUERY_OR_NODES}"
            gr.answers = answers
        nl = nl.removesuffix(f" {self.nlprov.UNION_QUERY_OR_NODES}")

        return nl


class CypherComparisonQueryWriter:
    def __init__(self, query: ComparisonQuery, classes=None, relations=None):
        self.query = query
        self.nlprov = BaseCypherNLProvider()
        self.indent = "  "
        self.graph = None
        self.classes = classes
        self.relations = relations

    def _add_with_variables(self, line, graph_id, graphs):
        for i in range(graph_id):
            line += f", {graphs[i].variable_name}0"
        return line

    def _insert_with_line(self, lines, graph_id, graphs):
        new_lines = []
        found_with = False
        for line in lines:
            if line.startswith("MATCH"):
                new_lines.append(line)
            elif line.startswith("WITH"):
                found_with = True
                new_lines.append(self._add_with_variables(line, graph_id, graphs))
            else:
                if not found_with:
                    l = f"WITH {graphs[graph_id].variable_name}0"
                    new_lines.append(self._add_with_variables(l, graph_id, graphs))
                    found_with = True
                new_lines.append(line)
        return new_lines

    def _get_return_operator_comparison_lines(self, query):
        line = "RETURN "
        graph = query.graphs[0]
        base_writer = CypherBaseGraphWriter(
            graph, classes=self.classes, relations=self.relations
        )
        comp_prop = query.comparison_properties[0]
        var_clause_1 = f"{graph.variable_name}0.{comp_prop}"
        var_clause_1 = base_writer._get_casting_enclosure(
            var_clause_1, graph.nodes[0].name, comp_prop
        )
        graph = query.graphs[1]
        base_writer = CypherBaseGraphWriter(
            graph, classes=self.classes, relations=self.relations
        )
        comp_prop = query.comparison_properties[1]
        var_clause_2 = f"{graph.variable_name}0.{comp_prop}"
        var_clause_2 = base_writer._get_casting_enclosure(
            var_clause_2, graph.nodes[0].name, comp_prop
        )
        line += f"{var_clause_1} {query.comparison_operator} {var_clause_2}"
        return [line]

    def _get_comparison_lines(self, query):
        query_lines = ["RETURN CASE"]
        for graph, comp_prop in zip(
            query.graphs[:-1], query.comparison_properties[:-1]
        ):
            line = self.indent + "WHEN"
            base_writer = CypherBaseGraphWriter(
                graph, classes=self.classes, relations=self.relations
            )
            var_clause_1 = f"{graph.variable_name}0.{comp_prop}"
            var_clause_1 = base_writer._get_casting_enclosure(
                var_clause_1, graph.nodes[0].name, comp_prop
            )
            for gr, prop in zip(query.graphs, query.comparison_properties):
                if graph != gr:
                    base_writer = CypherBaseGraphWriter(
                        gr, classes=self.classes, relations=self.relations
                    )
                    var_clause_2 = f"{gr.variable_name}0.{prop}"
                    var_clause_2 = base_writer._get_casting_enclosure(
                        var_clause_2, gr.nodes[0].name, comp_prop
                    )
                    line += f" {var_clause_1} {query.comparison_operator} {var_clause_2} AND"
            line = line.removesuffix("AND")
            line += f"THEN {graph.variable_name}0"
            if graph.answers[0].name:
                line += f".{graph.answers[0].name}"
            query_lines.append(line)
        line = f"{self.indent}ELSE {query.graphs[-1].variable_name}0"
        if query.graphs[-1].answers[0].name:
            line += f".{query.graphs[-1].answers[0].name}"
        query_lines.append(line)
        query_lines.append("END AS answer")
        return query_lines

    def get_graph_query_lines(self, query):
        base_writer = CypherBaseGraphWriter(
            query.graphs[0], classes=self.classes, relations=self.relations
        )
        base_writer.nlprov = self.nlprov
        query_lines = []
        for j in range(len(query.graphs)):
            graph = query.graphs[j]
            q_l = base_writer.get_graph_query_lines(graph)
            q_l = [i for i in q_l if not i.startswith("RETURN")]
            q_l = [
                i for i in q_l if not i.startswith("WITH")
            ]  # ok if no aggregators in graphs
            # q_l = self._insert_with_line(q_l, j, query.graphs)  # ok to disable if no aggregators in graphs
            query_lines += q_l

        if query.return_operation:
            query_lines += self._get_return_operator_comparison_lines(query)
        else:
            query_lines += self._get_comparison_lines(query)

        return query_lines

    def write_query(self):
        graph_lines = self.get_graph_query_lines(self.query)
        return "\n".join(graph_lines)

    def _get_comparison_return_operation_proto_nl(self, query):
        # intro: what is difference between/waht is sum between/ is
        nl = f"{self.nlprov.get_comparison_return_operation_question_intro(query.comparison_operator)} "
        # node (1) prop1
        ans_node = query.graphs[0].nodes[0]
        node_disamb = f"{self.nlprov.COMPARISON_QUERY_DISAMB_OPEN_PARENTHESIS}1{self.nlprov.COMPARISON_QUERY_DISAMB_CLOSED_PARENTHESIS}"
        nl += f"{self.nlprov.get_node_class_nl(ans_node.name)} {node_disamb} {self.nlprov.get_property_nl(query.comparison_properties[0], ans_node)} "
        # and/and/ greater than-less than-equal to
        nl += f"{self.nlprov.get_comparison_return_operation_question_middle(query.comparison_operator)} "
        # node (2) prop2
        ans_node = query.graphs[1].nodes[0]
        node_disamb = f"{self.nlprov.COMPARISON_QUERY_DISAMB_OPEN_PARENTHESIS}2{self.nlprov.COMPARISON_QUERY_DISAMB_CLOSED_PARENTHESIS}"
        nl += f"{self.nlprov.get_node_class_nl(ans_node.name)} {node_disamb} {self.nlprov.get_property_nl(query.comparison_properties[1], ans_node)}"
        return nl

    def _get_comparisons_props_proto_nl(self, graphs, g_id, query):
        nl = ""
        graph = graphs[g_id]
        ans_node = graph.nodes[graph.answers[0].node_id]
        node_disamb = f"{self.nlprov.COMPARISON_QUERY_DISAMB_OPEN_PARENTHESIS}{g_id+1}{self.nlprov.COMPARISON_QUERY_DISAMB_CLOSED_PARENTHESIS}"
        for i in range(len(graphs)):
            if i == g_id:
                continue
            nl += f"{self.nlprov.COMPARISON_QUERY_IF_PROP_CONDITION} "
            nl += f"{self.nlprov.get_node_class_nl(ans_node.name)} {node_disamb} {self.nlprov.get_property_nl(query.comparison_properties[g_id], ans_node)} "
            if query.comparison_operator == ">":
                nl += f"{self.nlprov.COMPARISON_QUERY_OPER_MAX} "
            elif query.comparison_operator == "<":
                nl += f"{self.nlprov.COMPARISON_QUERY_OPER_MIN} "
            else:
                raise ValueError(
                    f"Unsupported comparison operator in comparison query: {query.comparison_operator}"
                )
            ans_node_next = query.graphs[i].nodes[graph.answers[0].node_id]
            node_disamb_next = f"{self.nlprov.COMPARISON_QUERY_DISAMB_OPEN_PARENTHESIS}{i+1}{self.nlprov.COMPARISON_QUERY_DISAMB_CLOSED_PARENTHESIS}"
            nl += f"{self.nlprov.get_node_class_nl(ans_node_next.name)} {node_disamb_next} {self.nlprov.get_property_nl(query.comparison_properties[i], ans_node_next)}"
            nl += f" {self.nlprov.COMPARISON_QUERY_PROP_CONDITION_CONJUNCTION} "
        nl = nl.removesuffix(
            f" {self.nlprov.COMPARISON_QUERY_PROP_CONDITION_CONJUNCTION} "
        )
        return nl

    def _get_comparison_cases_proto_nl(self, query):
        proto_nl = f"{self.nlprov.COMPARISON_QUERY_QUESTION_INTRODUCTION} "
        for j in range(len(query.graphs)):
            graph = query.graphs[j]
            ans_node = graph.nodes[graph.answers[0].node_id]
            nl = ""
            if j > 0:
                nl = f"{self.nlprov.COMPARISON_QUERY_OTHERWISE_CONNECTOR} {self.nlprov.COMPARISON_QUERY_QUESTION_INTRODUCTION} "
            nl += f"{self.nlprov.COMPARISON_QUERY_TO_NODE} "
            if graph.answers[0].name:
                nl += f"{self.nlprov.get_property_nl(graph.answers[0].name, ans_node)} {self.nlprov.COMPARISON_QUERY_TO_PROP} "
            node_disamb = f"{self.nlprov.COMPARISON_QUERY_DISAMB_OPEN_PARENTHESIS}{j+1}{self.nlprov.COMPARISON_QUERY_DISAMB_CLOSED_PARENTHESIS}"
            nl += f"{self.nlprov.get_node_class_nl(ans_node.name)} {node_disamb} "
            if len(query.graphs) > j + 1:
                nl += self._get_comparisons_props_proto_nl(query.graphs, j, query)
            proto_nl += nl
        return proto_nl

    def write_proto_nl(self):
        base_writer = CypherBaseGraphWriter(
            self.query.graphs[0], classes=self.classes, relations=self.relations
        )
        base_writer.nlprov = self.nlprov

        nl = f"{self.nlprov.COMPARISON_QUERY_QUERIES_INTRO}"
        for i, gr in enumerate(self.query.graphs):
            answers = gr.answers
            gr.answers = []
            nl += f"{i+1}{self.nlprov.COMPARISON_QUERY_QUERY_LIST_SYMBOL} {base_writer.get_graph_proto_nl(gr)}{self.nlprov.COMPARISON_QUERY_QUERY_END}"
            gr.answers = answers
        if self.query.return_operation:
            nl += self._get_comparison_return_operation_proto_nl(self.query)
        else:
            nl += self._get_comparison_cases_proto_nl(self.query)
        return nl


class CypherCallSubQueryWriter:
    def __init__(self, query: CallSubQuery, classes=None, relations=None):
        self.query = query
        self.nlprov = BaseCypherNLProvider()
        self.indent = "  "
        self.graph = None
        self.classes = classes
        self.relations = relations

    def _modify_sub_return(self, lines, query):
        return_index = next(
            i for i, line in enumerate(lines) if line.startswith("RETURN")
        )
        line = lines[return_index]
        ret_symbols = []
        line = line.split(",")
        for i in range(len(line)):
            ret_symbol = f"{query.subquery_ret_variable_name}{i}"
            line[i] += f" AS {ret_symbol}"
            ret_symbols.append(ret_symbol)
        line = ",".join(line)

        lines[return_index] = line
        return lines, ret_symbols

    def _check_passed_answers_in_with(self, graph, passed_node_ids):
        # if there is a with statement it might not have x0 x1 that are passed inside call
        # so here we return a set of modified answer that returns that if needed
        answers = copy.deepcopy(graph.answers)
        for i in passed_node_ids:
            found_return = False
            for ans in answers:
                if (
                    ans.node_id == i
                    and (not ans.aggregator_name)
                    and (not ans.relation_answer)
                ):
                    found_return = True
            if not found_return:
                answers.append(Answer(i))
        return answers

    def get_graph_query_lines(self, query):
        base_writer = CypherBaseGraphWriter(
            query.graph, classes=self.classes, relations=self.relations
        )
        base_writer.nlprov = self.nlprov

        # get return line
        query_lines = base_writer.get_graph_query_lines(query.graph)
        return_index = next(
            i for i, line in enumerate(query_lines) if line.startswith("RETURN")
        )
        return_line = query_lines[return_index]
        after_return_lines = query_lines[return_index + 1 :]
        # get query lines with appropriate with statement, modify answers if necessary
        temp_answer = self._check_passed_answers_in_with(
            query.graph, query.passed_nodes_ids
        )
        orig_answer = query.graph.answers
        query.graph.answers = temp_answer
        query_lines = base_writer.get_graph_query_lines(query.graph)
        query.graph.answers = orig_answer
        return_index = next(
            i for i, line in enumerate(query_lines) if line.startswith("RETURN")
        )
        query_lines = query_lines[:return_index]

        passed_variables = ", ".join(
            [f"{query.graph.variable_name}{i}" for i in query.passed_nodes_ids]
        )
        call_line = f"CALL ({passed_variables}) {{"
        # wh_line = f"WITH {passed_variables}"
        query_lines += [call_line]

        sub_graph_lines = base_writer.get_graph_query_lines(query.sub_graph)
        sub_graph_lines, sub_ret_symbols = self._modify_sub_return(
            sub_graph_lines, query
        )
        query_lines += sub_graph_lines

        query_lines.append("}")

        return_line = [return_line] + sub_ret_symbols
        return_line = ", ".join(return_line)
        query_lines.append(return_line)
        query_lines += after_return_lines
        return query_lines

    def write_query(self):
        graph_lines = self.get_graph_query_lines(self.query)
        return "\n".join(graph_lines)

    def _get_intro_callsub_proto_nl(self, query, writer):
        writer.graph = query.sub_graph
        nl = f"{self.nlprov.CALLSUB_QUERY_INTRO_CALL} {self.nlprov.CALLSUB_QUERY_INTRO_ENTITY_POINTER} "
        ents = []
        for index, i in enumerate(query.passed_nodes_ids):
            e = self.nlprov.get_node_class_nl(query.graph.nodes[i].name)
            e += writer._get_node_answer_snippet_proto_nl(query.graph.nodes[i])
            e += f" {self.nlprov.OPEN_PARENTHESIS}{VARIABLE_NAMES[index].upper()}{self.nlprov.CLOSED_PARENTHESIS}"
            e = e.replace(
                f"{self.nlprov.COMMA} {self.nlprov.MIDDLE_NODE_QUESTION_INTRO} ",
                f"{self.nlprov.COMMA} ",
            )
            ents.append(e)
        nl += f" {self.nlprov.CALLSUB_QUERY_POINTER_CONJUNCTION} {self.nlprov.CALLSUB_QUERY_ENTITY_POINTER} ".join(
            ents
        )
        return nl

    def _modify_base_writer(self, writer, query, correspondences):

        def _modified_get_node_snippet_referenced_proto_nl(
            self, node, include_any=True, truncate_props=False
        ):
            nl = ""
            if node.id in self.injected_passed_nodes_ids:
                nl += f" {self.nlprov.CALLSUB_QUERY_ENTITY_POINTER_WITH_SYMBOLS} "

            if include_any and not node.properties and not node.aggregators:
                nl = f"{self.nlprov.PROTO_NL_TO_UNCONSTRAINED_NODE} {nl}"

            properties, is_name_props = self._split_is_name_properties(
                node.properties, node.name
            )
            if is_name_props:
                nl += self.nlprov.get_value_nl(is_name_props[0].value)
            else:
                nl += self.nlprov.get_node_class_nl(node.name)

            if node.id in self.injected_passed_nodes_ids:
                nl += f" {self.nlprov.OPEN_PARENTHESIS}{node.injected_var_name}{self.nlprov.CLOSED_PARENTHESIS} "

            if truncate_props:
                return nl

            if node.aggregators or properties:
                nl += f" {self.nlprov.CLASS_TO_PROPERTIES} "

            nl += self._get_aggregators_snippets_nl(node.aggregators, node)
            if node.aggregators and properties:
                nl += f" {self.nlprov.PROTO_NL_PROPERTY_AGGREGATOR_CONJUNCTION} "
            nl += self._get_properties_snippets_nl(properties, node)

            return nl

        from types import MethodType

        writer._get_node_snippet_proto_nl = MethodType(
            _modified_get_node_snippet_referenced_proto_nl, writer
        )
        injected_ids = [correspondences[i] for i in query.passed_nodes_ids]
        writer.injected_passed_nodes_ids = injected_ids
        return writer

    def _remove_any_from_referenced_sub_node_proto_nl(self, nl):
        nl = nl.replace(
            f"{self.nlprov.PROTO_NL_TO_UNCONSTRAINED_NODE}  {self.nlprov.CALLSUB_QUERY_ENTITY_POINTER_WITH_SYMBOLS}",
            f"{self.nlprov.CALLSUB_QUERY_ENTITY_POINTER}",
        )
        nl = nl.replace(
            f"{self.nlprov.PROTO_NL_TO_UNCONSTRAINED_NODE} {self.nlprov.CALLSUB_QUERY_ENTITY_POINTER_WITH_SYMBOLS}",
            f"{self.nlprov.CALLSUB_QUERY_ENTITY_POINTER}",
        )
        return nl

    def write_proto_nl(self):

        base_writer = CypherBaseGraphWriter(
            self.query.graph, classes=self.classes, relations=self.relations
        )
        base_writer.nlprov = self.nlprov

        nl = base_writer.get_graph_proto_nl(self.query.graph)
        nl = f"{nl} {self._get_intro_callsub_proto_nl(self.query, base_writer)}"

        nl = f"{nl} {self.nlprov.CALLSUB_QUERY_INTRO_TO_SUBQUERY}"

        rerooted_sub_graph = copy.deepcopy(self.query.sub_graph)
        ans_id = rerooted_sub_graph.answers[0].node_id
        reroot_corr = rerooted_sub_graph.reroot_graph(ans_id)

        for index, i in enumerate(self.query.passed_nodes_ids):
            rerooted_sub_graph.nodes[i].injected_var_name = VARIABLE_NAMES[
                index
            ].upper()

        base_writer = self._modify_base_writer(base_writer, self.query, reroot_corr)
        nl = f"{nl} {base_writer.get_graph_proto_nl(rerooted_sub_graph)}"

        nl = self._remove_any_from_referenced_sub_node_proto_nl(nl)

        return nl


class CypherYesNoQueryWriter:
    def __init__(self, query: YesNoQuery, classes=None, relations=None):
        self.query = query
        self.nlprov = BaseCypherNLProvider()
        self.indent = "  "
        self.graph = None
        self.classes = classes
        self.relations = relations

    def get_graph_query_lines(self, query):
        base_writer = CypherBaseGraphWriter(
            query.graph, classes=self.classes, relations=self.relations
        )
        base_lines = base_writer.get_graph_query_lines(query.graph)
        base_lines = [i for i in base_lines if not i.startswith("RETURN")]
        if query.condition_prop:
            ret_line = "RETURN "
            node = Node(0)
            node.name = query.graph.nodes[0].name
            node.properties.append(query.condition_prop)
            cond_line = base_writer._get_query_property_declaration(
                node, query.graph.variable_name
            )
            cond_line = cond_line.replace(" WHERE ", "")
            ret_line += cond_line
            base_lines.append(ret_line)
        else:
            base_lines = (
                [
                    "RETURN EXISTS {",
                ]
                + base_lines
                + [
                    "}",
                ]
            )
        return base_lines

    def write_query(self):
        graph_lines = self.get_graph_query_lines(self.query)
        return "\n".join(graph_lines)

    def _get_condition_nl(self, property, node):
        nl = f"{self.nlprov.YESNO_QUERY_COND_QUESTION} "
        if property.component and not property.component == "DATE":
            nl += f"{self.nlprov.get_component_nl(property.component)} {self.nlprov.COMPONENT_TO_PROPERTY} "
        prop_name = self.nlprov.get_property_nl(property.name, node)
        nl += f"{prop_name}"
        constr_nl = self.nlprov.get_constraint_snippet(property.constraint)
        if property.component and not property.component == "DATE":
            value_nl = self.nlprov.get_component_value_nl(
                property.value, property.component
            )
        else:
            value_nl = self.nlprov.get_value_nl(property.value)
        if property.constraint in CONSTRAINT_STRING_MATCHING:
            value_nl = f"{self.nlprov.CONSTR_STRING_MATCH_ENCLOSING}{value_nl}{self.nlprov.CONSTR_STRING_MATCH_ENCLOSING}"

        nl += f" {constr_nl} {value_nl}"
        nl += f" {self.nlprov.YESNO_QUERY_COND_TO_CLASS}"
        return nl

    def _get_exist_question_proto_nl(self, node):
        for p in node.properties:
            if self.nlprov.is_name_property(node.name, p.name):
                return self.nlprov.YESNO_QUERY_EXIST_QUESTION_IDENT
        return self.nlprov.YESNO_QUERY_EXIST_QUESTION

    def write_proto_nl(self):
        base_writer = CypherBaseGraphWriter(
            self.query.graph, classes=self.classes, relations=self.relations
        )
        base_writer.nlprov = self.nlprov
        nl = base_writer.get_graph_proto_nl(self.query.graph)

        if self.query.condition_prop:
            cond_nl = self._get_condition_nl(
                self.query.condition_prop, self.query.graph.nodes[0]
            )
            nl = f"{cond_nl} {nl}{self.nlprov.YESNO_QUERY_QUESTION_MARK}"
        else:
            nl = f"{self._get_exist_question_proto_nl(self.query.graph.nodes[0])} {nl}{self.nlprov.YESNO_QUERY_QUESTION_MARK}"

        return nl


class CypherMasterQueryWriter:
    def __init__(self, classes=None, relations=None):
        self.single_writer = CypherSingleQueryWriter(
            SingleQuery(), classes=classes, relations=relations
        )
        self.comparison_writer = CypherComparisonQueryWriter(
            None, classes=classes, relations=relations
        )
        self.union_writer = CypherUnionQueryWriter(
            None, classes=classes, relations=relations
        )
        self.callsub_writer = CypherCallSubQueryWriter(
            None, classes=classes, relations=relations
        )
        self.yesno_writer = CypherYesNoQueryWriter(
            None, classes=classes, relations=relations
        )
        self.nlprov = BaseCypherNLProvider()
        self.set_nl_provider(self.nlprov)

    def set_nl_provider(self, nlprov):
        self.nlprov = nlprov
        self.single_writer.nlprov = self.nlprov
        self.comparison_writer.nlprov = self.nlprov
        self.union_writer.nlprov = self.nlprov
        self.callsub_writer.nlprov = self.nlprov
        self.yesno_writer.nlprov = self.nlprov

    def write_query(self, query):
        if isinstance(query, SingleQuery):
            self.single_writer.query = query
            return self.single_writer.write_query()
        elif isinstance(query, ComparisonQuery):
            self.comparison_writer.query = query
            return self.comparison_writer.write_query()
        elif isinstance(query, UnionQuery):
            self.union_writer.query = query
            return self.union_writer.write_query()
        elif isinstance(query, CallSubQuery):
            self.callsub_writer.query = query
            return self.callsub_writer.write_query()
        elif isinstance(query, YesNoQuery):
            self.yesno_writer.query = query
            return self.yesno_writer.write_query()
        else:
            raise ValueError(f"Unknown query type passed to CypherMasterQueryWriter")

    def write_proto_nl(self, query):
        if isinstance(query, SingleQuery):
            self.single_writer.query = query
            self.single_writer.graph = query.graph
            return self.single_writer.write_proto_nl()
        elif isinstance(query, ComparisonQuery):
            self.comparison_writer.query = query
            return self.comparison_writer.write_proto_nl()
        elif isinstance(query, UnionQuery):
            self.union_writer.query = query
            return self.union_writer.write_proto_nl()
        elif isinstance(query, CallSubQuery):
            self.callsub_writer.query = query
            return self.callsub_writer.write_proto_nl()
        elif isinstance(query, YesNoQuery):
            self.yesno_writer.query = query
            return self.yesno_writer.write_proto_nl()
        else:
            raise ValueError(f"Unknown query type passed to CypherMasterQueryWriter")
