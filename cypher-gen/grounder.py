import json
import copy
import random
import neo4j.time
from itertools import combinations
from collections import defaultdict
from dateutil import parser as dateutilparser
from datetime import date, datetime, time, timedelta
from query_writer import (
    CypherSingleQueryWriter,
    CypherUnionQueryWriter,
    CypherComparisonQueryWriter,
    CypherBaseGraphWriter,
)
from query import SingleQuery, UnionQuery, ComparisonQuery, CallSubQuery, YesNoQuery
from utils import (
    Neo4jConnection,
    get_opposite_relation_node,
    process_returned_query_value,
    DATATYPES_COMPARABLE,
    DATATYPES_SUM,
    DATATYPES_AVERAGE,
    DATATYPES_COUNTABLE,
    DATATYPES_WITH_COMPONENTS,
    CONSTRAINT_COMPARABLES,
    CONSTRAINT_STRING_MATCHING,
    DATATYPES_STRING_MATCHABLE,
)
from graph import Answer, Property, iso_to_neo4j_duration


class BaseCypherGraphGrounder:
    def __init__(self, schema_path, uri=None, user=None, password=None):

        with open(schema_path, "r") as file:
            data = json.load(file)
        self.classes = data["classes"]
        self.relations = data["relations"]

        if not uri:
            uri = "bolt://localhost:7687"
        if not user:
            user = "neo4j"
        if not password:
            password = "neo4jneo4j"
        self.neo4j = Neo4jConnection(uri, user, password)

        self.max_iterations = 50
        self.max_res_iterations = 3
        self.pick_classes_max_iterations = 50
        self.offset_limit = 10

        self.force_answer_on_root = True

        self.classes_constraints = {"nodes": {}, "answers": {}}
        self.force_class = None
        self.force_relation = None
        self.ground_only_original_graph = False
        self.use_same_answer_set = False
        self.answer_combo_set = None
        self.possible_answer_nodes = []
        self.prob_nested_order_aggr_no_constraint = 0.8
        self.max_answers_num = 3
        self.allow_property_answers = True
        self.allow_aggregator_answers = True
        self.use_schema_field_string_matchable = False
        self.use_schema_field_is_orderable = False
        self.use_schema_field_is_averageable = False
        self.use_schema_field_is_summable = False
        self.use_schema_field_relation_is_countable = False
        self.prob_hop_relation_has_name = 0.4
        self.relations_max_same_type = 4
        self.relations_max_same_type_parallel = 3
        self.relations_max_query_stacked = 2
        self.relations_max_relation_stacked = 3
        self.prob_relation_stacked = 0.01
        self.prob_relation_stacked_any = 0.1
        self.nodes_max_same_type = 4
        self.nodes_max_with_constraints = 4
        self.nodes_edge_max_without_constraints = 1
        self.nodes_max_constraints_single_node = 2
        self.prob_node_multiple_constraints = 0.05
        self.prob_node_or_disjunction_constraint = 0.1
        self.prob_comparable_constraint = 0.4
        self.prob_string_matchable_constraint = 0.1
        self.prob_constraint_negation = 0.2
        self.prob_is_nullable_constraint = 0.1
        self.prob_answer_return_property = 0.5
        self.prob_answer_having_aggregator = 0.15
        self.prob_answer_rel_having_aggregator = 0.15
        self.prob_answer_relation = 0.05
        self.prob_answer_be_nested_aggregator = 0.2
        self.prob_answer_rel_be_nested_aggregator = 0.1
        self.prob_answer_count_aggr_property = 0.05
        self.prob_group_by_prop_answer = 0.1
        self.prob_limit_answer = 0.01
        self.limit_answer_max = 6
        self.avoid_mix_whole_prop_answers = True
        self.avoid_return_aggregator_same_node = True
        self.identifier_property_only_in_edge_node = True
        self.no_identifier_property_in_answer_node = True
        self.scale_comparable_constraints = True
        self.scale_number_max_percentage = 10
        self.scale_date_max_days_offset = 1000
        self.scale_float_smart_round = True
        self.grounder_datetime_reset_time = True
        self.prob_count_optional_match = 0.5
        self.prob_answer_aggr_is_sum = 0.2
        self.prob_answer_aggr_is_avg = 0.2
        self.prob_answer_aggr_is_count = 0.2
        self.prob_answer_aggr_is_max = 0.2
        self.prob_answer_aggr_is_min = 0.2
        self.prob_answer_rel_aggr_is_sum = 0.2
        self.prob_answer_rel_aggr_is_avg = 0.2
        self.prob_answer_rel_aggr_is_count = 0.2
        self.prob_answer_rel_aggr_is_max = 0.2
        self.prob_answer_rel_aggr_is_min = 0.2
        self.aggr_max_min_top_n = True
        self.aggr_max_min_top_n_prob = 0.3
        self.aggr_max_min_top_n_max = 5
        self.aggr_max_min_top_n_infinite_prob = 0.3
        self.prob_relation_constraint = 0.05
        self.relations_max_with_constraints = 1
        self.relations_max_constraints_single_relation = 2
        self.prob_relation_multiple_constraints = 0.4

        self.prob_constraint_contains = 0.33
        self.prob_constraint_starts_with = 0.33
        self.prob_constraint_ends_with = 0.33
        self.prob_constraint_starts_with_full_word = 0.2
        self.prob_constraint_ends_with_full_word = 0.2

        self.prob_constraint_greater = 0.25
        self.prob_constraint_greater_equal = 0.25
        self.prob_constraint_less = 0.25
        self.prob_constraint_less_equal = 0.25

        self.prob_property_component = 0.3
        self.prob_prop_component_date_year = 0.33
        self.prob_prop_component_date_month = 0.33
        self.prob_prop_component_date_day = 0.33
        self.prob_prop_component_time_hour = 0.25
        self.prob_prop_component_time_minute = 0.25
        self.prob_prop_component_time_second = 0.25
        self.prob_prop_component_time_microsecond = 0.25
        self.prob_prop_component_datetime_year = 0.166
        self.prob_prop_component_datetime_month = 0.166
        self.prob_prop_component_datetime_day = 0.166
        self.prob_prop_component_datetime_hour = 0.166
        self.prob_prop_component_datetime_minute = 0.166
        self.prob_prop_component_datetime_second = 0.166
        self.prob_prop_component_datetime_date = 0.166
        self.prob_prop_component_localdatetime_year = 0.166
        self.prob_prop_component_localdatetime_month = 0.166
        self.prob_prop_component_localdatetime_day = 0.166
        self.prob_prop_component_localdatetime_hour = 0.166
        self.prob_prop_component_localdatetime_minute = 0.166
        self.prob_prop_component_localdatetime_second = 0.166
        self.prob_prop_component_point_x = 0.33
        self.prob_prop_component_point_y = 0.33
        self.prob_prop_component_point_z = 0.33

    def _execute_query(self, query: str):
        results = self.neo4j.query(query)
        return results

    def _get_query_with_limit_offset(self, query, variable_letter):
        cq = query.split("\n")
        if cq[-1].startswith("LIMIT"):
            cq = cq[:-1]
        if cq[-1].startswith("ORDER"):
            cq = cq[:-1]
        cq[-1] = f"RETURN COUNT({variable_letter}0)"
        cq = "\n".join(cq)
        results = self._execute_query(cq)
        tot = results[0][f"COUNT({variable_letter}0)"]
        offset = random.randint(0, max(0, tot - self.offset_limit))
        query += f"\nSKIP {offset}\nLIMIT {self.offset_limit}"
        return query

    def set_config_parameters(self, config):
        self.max_iterations = config.grounder_max_iterations
        self.max_res_iterations = config.grounder_max_res_iterations
        self.use_schema_field_string_matchable = (
            config.use_schema_field_string_matchable
        )
        self.use_schema_field_is_orderable = config.use_schema_field_is_orderable
        self.use_schema_field_is_averageable = config.use_schema_field_is_averageable
        self.use_schema_field_is_summable = config.use_schema_field_is_summable
        self.use_schema_field_relation_is_countable = (
            config.use_schema_field_relation_is_countable
        )
        self.prob_hop_relation_has_name = config.prob_hop_relation_has_name
        self.relations_max_same_type = config.relations_max_same_type
        self.relations_max_same_type_parallel = config.relations_max_same_type_parallel
        self.relations_max_query_stacked = config.relations_max_query_stacked
        self.relations_max_relation_stacked = config.relations_max_relation_stacked
        self.prob_relation_stacked = config.prob_relation_stacked
        self.prob_relation_stacked_any = config.prob_relation_stacked_any
        self.nodes_max_same_type = config.nodes_max_same_type
        self.nodes_max_with_constraints = config.nodes_max_with_constraints
        self.nodes_edge_max_without_constraints = (
            config.nodes_edge_max_without_constraints
        )
        self.force_class = config.force_class
        self.force_relation = config.force_relation
        self.prob_nested_order_aggr_no_constraint = (
            config.prob_nested_order_aggr_no_constraint
        )
        self.max_answers_num = config.answers_max_number
        self.prob_answer_return_property = config.prob_answer_return_property
        self.prob_answer_having_aggregator = config.prob_answer_be_aggregator
        self.prob_answer_rel_having_aggregator = config.prob_answer_rel_be_aggregator
        self.prob_answer_relation = config.prob_answer_be_relation
        self.prob_answer_be_nested_aggregator = config.prob_answer_be_nested_aggregator
        self.prob_answer_rel_be_nested_aggregator = (
            config.prob_answer_rel_be_nested_aggregator
        )
        self.prob_answer_count_aggr_property = config.prob_answer_count_aggr_property
        self.prob_group_by_prop_answer = config.prob_group_by_prop_answer
        self.prob_limit_answer = config.prob_limit_answer
        self.limit_answer_max = config.limit_answer_max
        self.avoid_mix_whole_prop_answers = config.avoid_mix_whole_prop_answers
        self.avoid_return_aggregator_same_node = (
            config.avoid_return_aggregator_same_node
        )
        self.neo4j.transaction_timeout = config.neo4j_transaction_timeout
        self.identifier_property_only_in_edge_node = (
            config.identifier_properties_only_in_edge_nodes
        )
        self.no_identifier_property_in_answer_node = (
            config.no_identifier_property_in_answer_node
        )
        self.nodes_max_constraints_single_node = (
            config.nodes_max_constraints_single_node
        )
        self.prob_node_multiple_constraints = config.prob_node_multiple_constraints
        self.prob_node_or_disjunction_constraint = (
            config.prob_node_or_disjunction_constraint
        )
        self.prob_comparable_constraint = config.prob_comparable_constraint
        self.prob_string_matchable_constraint = config.prob_string_matchable_constraint
        self.prob_constraint_negation = config.prob_constraint_negation
        self.prob_is_nullable_constraint = config.prob_is_nullable_constraint
        self.scale_comparable_constraints = config.scale_comparable_constraints
        self.scale_number_max_percentage = config.scale_number_max_percentage
        self.scale_date_max_days_offset = config.scale_date_max_days_offset
        self.scale_float_smart_round = config.scale_float_smart_round
        self.grounder_datetime_reset_time = config.grounder_datetime_reset_time
        self.prob_count_optional_match = config.prob_count_optional_match
        self.prob_answer_aggr_is_sum = config.prob_answer_aggr_is_sum
        self.prob_answer_aggr_is_avg = config.prob_answer_aggr_is_avg
        self.prob_answer_aggr_is_count = config.prob_answer_aggr_is_count
        self.prob_answer_aggr_is_max = config.prob_answer_aggr_is_max
        self.prob_answer_aggr_is_min = config.prob_answer_aggr_is_min
        self.prob_answer_rel_aggr_is_sum = config.prob_answer_rel_aggr_is_sum
        self.prob_answer_rel_aggr_is_avg = config.prob_answer_rel_aggr_is_avg
        self.prob_answer_rel_aggr_is_count = config.prob_answer_rel_aggr_is_count
        self.prob_answer_rel_aggr_is_max = config.prob_answer_rel_aggr_is_max
        self.prob_answer_rel_aggr_is_min = config.prob_answer_rel_aggr_is_min
        self.aggr_max_min_top_n = config.aggr_max_min_top_n
        self.aggr_max_min_top_n_prob = config.aggr_max_min_top_n_prob
        self.aggr_max_min_top_n_max = config.aggr_max_min_top_n_max
        self.aggr_max_min_top_n_infinite_prob = config.aggr_max_min_top_n_infinite_prob
        self.prob_relation_constraint = config.prob_relation_constraint
        self.relations_max_with_constraints = config.relations_max_with_constraints
        self.relations_max_constraints_single_relation = (
            config.relations_max_constraints_single_relation
        )
        self.prob_relation_multiple_constraints = (
            config.prob_relation_multiple_constraints
        )

        self.prob_constraint_contains = config.prob_constraint_contains
        self.prob_constraint_starts_with = config.prob_constraint_starts_with
        self.prob_constraint_ends_with = config.prob_constraint_ends_with
        self.prob_constraint_starts_with_full_word = (
            config.prob_constraint_starts_with_full_word
        )
        self.prob_constraint_ends_with_full_word = (
            config.prob_constraint_ends_with_full_word
        )

        self.prob_constraint_greater = config.prob_constraint_greater
        self.prob_constraint_greater_equal = config.prob_constraint_greater_equal
        self.prob_constraint_less = config.prob_constraint_less
        self.prob_constraint_less_equal = config.prob_constraint_less_equal

        self.prob_property_component = config.prob_property_component
        self.prob_prop_component_date_year = config.prob_prop_component_date_year
        self.prob_prop_component_date_month = config.prob_prop_component_date_month
        self.prob_prop_component_date_day = config.prob_prop_component_date_day
        self.prob_prop_component_time_hour = config.prob_prop_component_time_hour
        self.prob_prop_component_time_minute = config.prob_prop_component_time_minute
        self.prob_prop_component_time_second = config.prob_prop_component_time_second
        self.prob_prop_component_time_microsecond = (
            config.prob_prop_component_time_microsecond
        )
        self.prob_prop_component_datetime_year = (
            config.prob_prop_component_datetime_year
        )
        self.prob_prop_component_datetime_month = (
            config.prob_prop_component_datetime_month
        )
        self.prob_prop_component_datetime_day = config.prob_prop_component_datetime_day
        self.prob_prop_component_datetime_hour = (
            config.prob_prop_component_datetime_hour
        )
        self.prob_prop_component_datetime_minute = (
            config.prob_prop_component_datetime_minute
        )
        self.prob_prop_component_datetime_second = (
            config.prob_prop_component_datetime_second
        )
        self.prob_prop_component_datetime_date = (
            config.prob_prop_component_datetime_date
        )
        self.prob_prop_component_localdatetime_year = (
            config.prob_prop_component_localdatetime_year
        )
        self.prob_prop_component_localdatetime_month = (
            config.prob_prop_component_localdatetime_month
        )
        self.prob_prop_component_localdatetime_day = (
            config.prob_prop_component_localdatetime_day
        )
        self.prob_prop_component_localdatetime_hour = (
            config.prob_prop_component_localdatetime_hour
        )
        self.prob_prop_component_localdatetime_minute = (
            config.prob_prop_component_localdatetime_minute
        )
        self.prob_prop_component_localdatetime_second = (
            config.prob_prop_component_localdatetime_second
        )
        self.prob_prop_component_point_x = config.prob_prop_component_point_x
        self.prob_prop_component_point_y = config.prob_prop_component_point_y
        self.prob_prop_component_point_z = config.prob_prop_component_point_z

    def reset_constraints(self, config=None):
        self.classes_constraints = {"nodes": {}, "answers": {}}
        self.ground_only_original_graph = False
        self.use_same_answer_set = False
        self.answer_combo_set = None
        self.possible_answer_nodes = []
        self.max_answers_num = 3
        self.allow_property_answers = True
        self.allow_aggregator_answers = True
        self.force_answer_on_root = True
        self.prob_limit_answer = 0.01
        if config:
            self.set_config_parameters(config)

    def _filter_constraints_node_candidates(self, node, candidates):
        if self.classes_constraints["nodes"].get(node.id):
            candidates = [
                i
                for i in candidates
                if i in self.classes_constraints["nodes"][node.id]["name"]
            ]
        return candidates

    def _filter_constraints_relations_node_candidates(
        self, node, candidates, provenance
    ):
        if self.classes_constraints["nodes"].get(node.id):
            candidates = [
                i
                for i in candidates
                if i[provenance] in self.classes_constraints["nodes"][node.id]["name"]
            ]
        return candidates

    def _filter_relations_aggregators_candidates(self, candidate_relations, relation):
        if relation.aggregators:
            if any(
                aggr.name != "COUNT" or (aggr.name == "COUNT" and aggr.property)
                for aggr in relation.aggregators
            ):
                candidate_relations = [
                    i for i in candidate_relations if len(i["properties"]) > 0
                ]
        return candidate_relations

    def _filter_answers_same_nodo_prop_whole(self, combos):
        # keep or all answers with return property, or all with return None (whole node)
        keep_only_prop_answer = random.random() < self.prob_answer_return_property
        new_combos = []
        for i in combos:
            if i[1]:
                if keep_only_prop_answer:
                    new_combos.append(i)
            else:
                if not keep_only_prop_answer:
                    new_combos.append(i)
        if new_combos:
            return new_combos
        return combos  # otherwise they were all same type

    def _adjust_prop_whole_answer_combo(self, combo):
        answer_combos = combo[2]
        # divide in combo with aggr, then combo with same number and rel true or false
        node_combos = [[] for _ in range(15)]
        rel_combos = [[] for _ in range(15)]
        aggr_combos = []
        for c in answer_combos:
            if c[2]:  # aggr
                aggr_combos.append(c)
            else:
                if c[3]:  # is_rel
                    rel_combos[c[0]].append(c)
                else:
                    node_combos[c[0]].append(c)
        final_answers = []
        for c in node_combos + rel_combos:
            if len(c) > 1:
                final_answers += self._filter_answers_same_nodo_prop_whole(c)
            else:
                final_answers += c
        final_answers += aggr_combos
        combo = (combo[0], combo[1], final_answers)
        return combo

    def _adjust_aggr_nodes_answer_combo(self, combo):
        answer_combos = combo[2]
        # divide in combo with same node number and rel true or false
        node_combos = [[] for _ in range(15)]
        rel_combos = [[] for _ in range(15)]
        for c in answer_combos:
            if c[3]:  # is_rel
                rel_combos[c[0]].append(c)
            else:
                node_combos[c[0]].append(c)
        final_answers = []
        for c in node_combos + rel_combos:
            # divide in those with aggregator and those not, and keep only one of the two
            no_aggr = []
            with_aggr = []
            for i in c:
                if i[2]:  # has aggr
                    with_aggr.append(i)
                else:
                    no_aggr.append(i)
            if no_aggr and with_aggr:
                if random.random() < self.prob_answer_having_aggregator:
                    final_answers += with_aggr
                else:
                    final_answers += no_aggr
            else:
                final_answers += no_aggr
                final_answers += with_aggr
        combo = (combo[0], combo[1], final_answers)
        return combo

    def _adjust_nested_aggr_nodes_answer_combo(self, combo):
        answer_combos = combo[2]
        final_answers = []
        for c in answer_combos:
            if (
                c[0] == 0 and c[2] and "$" in c[2] and not c[3]
            ):  # Do not allow nested aggregator in answer node
                aggr = c[2].split("$")
                aggr = aggr[1]
                new_c = (c[0], c[1], aggr, c[3])
                final_answers.append(new_c)
            else:
                final_answers.append(c)

        final_answers = list(set(final_answers))

        combo = (combo[0], combo[1], final_answers)
        return combo

    def _does_combo_respect_options(self, combo, graph):
        nodes_tg = combo[0]
        if len(nodes_tg) > self.nodes_max_with_constraints:
            return False
        if len(graph.nodes) == 1:
            return True  # if only one node we do not consider it an edge node
        edge_nodes = [n.id for n in graph.nodes if n.is_edge_node]
        edge_nodes = [i for i in edge_nodes if i not in nodes_tg]
        if len(edge_nodes) > self.nodes_edge_max_without_constraints:
            return False
        return True

    def _erase_ans_aggr_prop_from_graph(self, graph):
        graph.answers = []
        for node in graph.nodes:
            node.properties = []
            node.aggregators = []
        for rel in graph.relations:
            rel.properties = []
            rel.aggregators = []

    def _get_node_aggr_prop_answer_combo(self, graph, node_id):
        prop = (
            f"prop{random.randint(0, 1000)}"
            if random.random() < self.prob_answer_return_property
            else None
        )

        aggrs = [
            "MIN",
            "MAX",
            "COUNT",
            "SUM",
            "AVG",
        ]  # TODO NEED LIST OF AGGREGATORS SOMEWHERE
        aggrs_weights = (
            self.prob_answer_aggr_is_min,
            self.prob_answer_aggr_is_max,
            self.prob_answer_aggr_is_count,
            self.prob_answer_aggr_is_sum,
            self.prob_answer_aggr_is_avg,
        )
        aggr = (
            random.choices(aggrs, weights=aggrs_weights, k=1)[0]
            if random.random() < self.prob_answer_having_aggregator
            and not next(
                n for n in graph.nodes if n.id == node_id
            ).aggregators  # no aggregator answer in node with aggregator
            else None
        )
        if aggr:
            prop = "prop"  # TODO if aggregator there must be a property? CHECK THIS
            if aggr == "COUNT":
                if random.random() > self.prob_answer_count_aggr_property:
                    prop = None
            if aggr in ("COUNT"):
                if random.random() < self.prob_answer_be_nested_aggregator:
                    outer_aggr = ["AVG", "SUM"]
                    outer_aggr = random.choice(outer_aggr)
                    aggr = f"{outer_aggr}${aggr}"

        return prop, aggr

    def _get_relation_aggr_prop_answer_combo(self, graph, relation_id):
        prop = f"prop{random.randint(0, 1000)}"

        aggrs = [
            "MIN",
            "MAX",
            "COUNT",
            "SUM",
            "AVG",
        ]
        aggrs_weights = (
            self.prob_answer_rel_aggr_is_min,
            self.prob_answer_rel_aggr_is_max,
            self.prob_answer_rel_aggr_is_count,
            self.prob_answer_rel_aggr_is_sum,
            self.prob_answer_rel_aggr_is_avg,
        )
        aggr = (
            random.choices(aggrs, weights=aggrs_weights, k=1)[0]
            if random.random() < self.prob_answer_rel_having_aggregator
            else None
        )
        if aggr:
            f"prop{random.randint(0, 1000)}"
            if aggr == "COUNT":
                prop = None
            if aggr in ("COUNT"):
                if random.random() < self.prob_answer_rel_be_nested_aggregator:
                    outer_aggr = ["AVG", "SUM"]
                    outer_aggr = random.choice(outer_aggr)
                    aggr = f"{outer_aggr}${aggr}"

        return prop, aggr

    def _generate_single_answer_combo(self, graph):
        possible_nodes = [n.id for n in graph.nodes]
        if "possible_node_ids" in self.classes_constraints["answers"]:
            possible_nodes = self.classes_constraints["answers"]["possible_node_ids"]

        if self.possible_answer_nodes:
            possible_nodes = self.possible_answer_nodes

        # if a node has a sum, avg or count aggregator it should not be an answer
        nodes_with_s_a_c_aggrs = [
            n.id
            for n in graph.nodes
            if any(a for a in n.aggregators if a.name in ("SUM", "AVG", "COUNT"))
        ]
        possible_nodes = [i for i in possible_nodes if i not in nodes_with_s_a_c_aggrs]
        if not possible_nodes:
            possible_nodes = [0]

        n_id = random.choice(possible_nodes)
        prop, aggr = self._get_node_aggr_prop_answer_combo(graph, n_id)

        r_prop = False
        if graph.relations:
            r_prop = random.random() < self.prob_answer_relation
            if r_prop:
                r_cand = [r for r in graph.relations if not r.hop_min]
                rels_with_s_a_c_aggrs_id = [
                    n.id
                    for n in graph.relations
                    if any(
                        a for a in n.aggregators if a.name in ("SUM", "AVG", "COUNT")
                    )
                ]
                r_cand = [r for r in r_cand if r.id not in rels_with_s_a_c_aggrs_id]
                if r_cand:
                    n_id = random.choice([r.id for r in r_cand])
                    prop, aggr = self._get_relation_aggr_prop_answer_combo(graph, n_id)
                else:
                    r_prop = False

        if not self.allow_property_answers:
            prop = None
        if not self.allow_aggregator_answers:
            aggr = None

        return (n_id, prop, aggr, r_prop)

    def _generate_graph_answer_combo(self, graph):
        # single combo is node_id, prop_name or None, aggregator_name or None, True/false if rel_property
        if self.answer_combo_set:
            if self.use_same_answer_set:
                return self.answer_combo_set

        choices = [i + 1 for i in range(self.max_answers_num)]
        num_ans = random.choices(choices, weights=[x**0.5 for x in choices[::-1]], k=1)[
            0
        ]  # TODO implement random num of answers better. Current: Power-law decay to bias toward smaller choices.
        answers = [self._generate_single_answer_combo(graph) for _ in range(num_ans)]
        if self.force_answer_on_root:
            answers[0] = (
                0,
                answers[0][1],
                answers[0][2],
                False,
            )  # force one answer on root node
        answers = list(set(answers))

        if self.use_same_answer_set:
            if not self.answer_combo_set:
                self.answer_combo_set = answers
            return self.answer_combo_set
        return answers

    def _add_multiple_properties_combo(
        self, combo, prob_multiple_constraints, max_constraints_single_id
    ):
        nodes_id = set(combo)
        for n_id in nodes_id:
            if random.random() < prob_multiple_constraints:
                times = random.randint(
                    1, max_constraints_single_id - 1
                )  # TODO choose how many repeats differently, 3 less likely than 2
                combo = combo + (n_id,) * times
        return combo

    def _get_relation_combo(self, relations):
        if random.random() > self.prob_relation_constraint or not relations:
            return ()
        relations = [i for i in relations if not i.hop_min]
        if not relations:
            return ()
        relations = [i.id for i in relations]
        combo = tuple(
            random.sample(
                relations, min(self.relations_max_with_constraints, len(relations))
            )
        )
        combo = self._add_multiple_properties_combo(
            combo,
            self.prob_relation_multiple_constraints,
            self.relations_max_constraints_single_relation,
        )
        return combo

    def _get_combo_from_graph(self, graph):
        # TODO CHANGE THIS TO ALLOW MULTIPLE PROPERTIES INSTANTIATED
        # TODO CHANGE THIS TO ALLOW answer outer aggregators
        n_ids = set([n.id for n in graph.nodes if n.properties])
        r_ids = set([r.id for r in graph.relations if r.properties])
        ans = [
            (i.node_id, i.name, i.aggregator_name, i.relation_answer)
            for i in graph.answers
        ]
        return (tuple(n_ids), tuple(r_ids), ans)

    def _get_to_ground_combos(self, graph):
        # return combinations of ids of nodes and relations and answers to be grounded
        if self.ground_only_original_graph:
            return [self._get_combo_from_graph(graph)]

        nodes_n = len(graph.nodes)
        result = []
        result.append(())
        for r in range(1, nodes_n + 1):
            for combo in combinations(range(0, nodes_n), r):
                result.append(combo)

        result = [
            self._add_multiple_properties_combo(
                combo,
                self.prob_node_multiple_constraints,
                self.nodes_max_constraints_single_node,
            )
            for combo in result
        ]

        # relations to ground
        result = [(i, ()) for i in result]
        result_rels = [
            (i[0], self._get_relation_combo(graph.relations)) for i in result
        ]
        # result_rels = [i for i in result_rels if len(i[1]) > 0]
        result = result_rels  # TODO decide whether to put += and uncomment previous line so that relation properties are just added as additional combos

        # answers
        result = [
            (i[0], i[1], self._generate_graph_answer_combo(graph)) for i in result
        ]

        if self.avoid_mix_whole_prop_answers:
            result = [self._adjust_prop_whole_answer_combo(combo) for combo in result]

        if self.avoid_return_aggregator_same_node:
            result = [self._adjust_aggr_nodes_answer_combo(combo) for combo in result]

        result = [
            self._adjust_nested_aggr_nodes_answer_combo(combo) for combo in result
        ]

        result = [
            combo for combo in result if self._does_combo_respect_options(combo, graph)
        ]

        return result

    def _get_is_new_prop_disjunction_or(self, graph, node_id, is_rel=False):
        # can new prop be a disjunction or? yes if probability allows it and is at least
        # the second property in that node or relation
        if not random.random() < self.prob_node_or_disjunction_constraint:
            return False
        if is_rel:
            return len(graph.relations[node_id].properties) > 0
        else:
            return len(graph.nodes[node_id].properties) > 0

    def _get_to_ground_info_prop_ans(self, graph, combo, orig_info):
        # get the answer, aggregator, properties object for the graph based on the ids of combo
        # WARNING graph existing answers and properties will be erased
        self._erase_ans_aggr_prop_from_graph(graph)

        aggregators = orig_info["aggregators"]
        for a, n in zip(aggregators, graph.nodes):
            n.aggregators = copy.deepcopy(a)
        rel_aggregators = orig_info["rel_aggregators"]
        for a, r in zip(rel_aggregators, graph.relations):
            r.aggregators = copy.deepcopy(a)
        for i in combo[0]:
            graph.set_property(
                i,
                property_name="prop",
                constraint="=",
                or_disjunction=self._get_is_new_prop_disjunction_or(graph, i),
            )
        for i in combo[1]:
            graph.set_relation_property(
                i,
                property_name="rel_prop",
                or_disjunction=self._get_is_new_prop_disjunction_or(
                    graph, i, is_rel=True
                ),
            )
        for i in combo[2]:
            aggr_name = i[2]
            out_aggr_name = None
            if aggr_name and "$" in aggr_name:
                aggr_name = aggr_name.split("$")
                out_aggr_name = aggr_name[0]
                aggr_name = aggr_name[1]
            graph.set_answer(
                i[0],
                property_name=i[1],
                aggregator_name=aggr_name,
                outer_aggregator_name=out_aggr_name,
                relation_answer=i[3],
            )

        info = {
            "answers": [i for i in graph.answers],
            "aggregators": [i.aggregators for i in graph.nodes],
            "rel_aggregators": [i.aggregators for i in graph.relations],
            "node_properties": [i.properties for i in graph.nodes],
            "rel_properties": [i.properties for i in graph.relations],
        }
        self._erase_ans_aggr_prop_from_graph(graph)
        return info

    def _get_to_ground_informations(self, graph, combos, orig_infos):
        if self.ground_only_original_graph:
            return [orig_infos]

        infos = []
        for combo in combos:
            infos.append(self._get_to_ground_info_prop_ans(graph, combo, orig_infos))
        return infos

    def _check_if_above_max_parallel_relations(self, node, from_relation):
        counts = defaultdict(
            int
        )  # TODO same name relations with different domain is counted as same
        for rel in node.relations:
            if rel != from_relation:
                counts[rel.name] += 1
        for _, value in counts.items():
            if value > self.relations_max_same_type_parallel:
                return False
        return True

    def _check_if_above_max_nodes_relations(self, graph):
        counts_nodes = defaultdict(int)
        counts_rels = defaultdict(
            int
        )  # TODO same name relations with different domain is counted as same
        for node in graph.nodes:
            counts_nodes[node.name] += 1
        for rel in graph.relations:
            counts_rels[rel.name] += 1
        for _, value in counts_nodes.items():
            if value > self.nodes_max_same_type:
                return False
        for _, value in counts_rels.items():
            if value > self.relations_max_same_type:
                return False
        return True

    def _check_if_force_classes_relations(self, graph):
        does_force_class = True
        if self.force_class:
            does_force_class = False
            for node in graph.nodes:
                if node.name in self.force_class:
                    does_force_class = True
                    break

        does_force_relation = True
        if self.force_relation:
            does_force_relation = False
            for rel in graph.relations:
                if rel.name in self.force_relation:
                    does_force_relation = True
                    break

        if self.force_class and self.force_relation:
            return does_force_class or does_force_relation
        return does_force_class and does_force_relation

    def _pick_node_class(self, node):
        # TODO Pick classes based on modifiers (and properties!?)
        candidates = list(self.classes)
        candidates = self._filter_constraints_node_candidates(node, candidates)
        if not candidates:
            return False
        node.name = random.choice(candidates)
        return True

    def _pick_relation_class(self, relation, from_node):
        # TODO Pick class based on rel properties
        dest_node = get_opposite_relation_node(relation, from_node)
        if relation.in_node == from_node:
            from_node_provenance = "domain"
            dest_node_provenance = "range"
        else:
            from_node_provenance = "range"
            dest_node_provenance = "domain"

        candidate_relations = [
            rel for rel in self.relations if rel[from_node_provenance] == from_node.name
        ]
        candidate_relations = self._filter_relations_aggregators_candidates(
            candidate_relations, relation
        )
        candidate_relations = self._filter_constraints_relations_node_candidates(
            dest_node, candidate_relations, dest_node_provenance
        )
        if not candidate_relations:
            return False, dest_node
        rel_type = random.choice(candidate_relations)
        relation.name = rel_type["label"]
        dest_node.name = rel_type[dest_node_provenance]

        return True, dest_node

    def _pick_recursive_relations_node_classes(self, relation, from_node, graph):
        is_valid_pick, dest_node = self._pick_relation_class(relation, from_node)
        if not is_valid_pick:
            return False

        is_valid_pick = True
        for rel in dest_node.relations:
            if rel != relation:
                is_valid_pick = (
                    is_valid_pick
                    and self._pick_recursive_relations_node_classes(
                        rel, dest_node, graph
                    )
                )
        is_valid_pick = is_valid_pick and self._check_if_above_max_parallel_relations(
            dest_node, relation
        )

        return is_valid_pick

    def _pick_loop_node_relation(self, graph):
        loop_rel = graph.loop_relation
        parallel_rel = next(
            (
                rel
                for rel in graph.relations
                if (
                    rel.in_node.id == loop_rel.in_node.id
                    and rel.out_node.id == loop_rel.out_node.id
                )
                or (
                    rel.in_node.id == loop_rel.out_node.id
                    and rel.out_node.id == loop_rel.in_node.id
                )
            ),
            None,
        )
        candidate_relations = [
            rel["label"]
            for rel in self.relations
            if (
                rel["domain"] == loop_rel.in_node.name
                and rel["range"] == loop_rel.out_node.name
            )
            or (
                rel["domain"] == loop_rel.out_node.name
                and rel["range"] == loop_rel.in_node.name
            )
        ]
        candidate_relations = [i for i in candidate_relations if i != parallel_rel.name]
        if not candidate_relations:
            return False
        graph.loop_relation.name = random.choice(candidate_relations)
        return True

    def _get_hop_relation(self, graph):
        for r in graph.relations:
            if r.hop_min:
                return r
        return None

    def _reset_multi_rel(self, graph):
        for relation in graph.relations:
            relation.multi_rel = False
            relation.multi_rel_names = []

    def _pick_multi_rel_relations(self, graph):
        stacked_rel_num = 0
        for relation in graph.relations:
            if stacked_rel_num == self.relations_max_query_stacked:
                return True
            if graph.loop_relation and (  # avoid multi rel if loop rel
                set([relation.in_node.id, relation.out_node.id])
                == set(
                    [graph.loop_relation.in_node.id, graph.loop_relation.out_node.id]
                )
            ):
                continue
            if relation.aggregators:  # avoid multi rel if aggregators
                continue

            candidate_relations = [
                rel["label"]
                for rel in self.relations
                if (
                    rel["domain"] == relation.in_node.name
                    and rel["range"] == relation.out_node.name
                )
                or (
                    rel["domain"] == relation.out_node.name
                    and rel["range"] == relation.in_node.name
                )
            ]
            candidate_relations = [i for i in candidate_relations if i != relation.name]
            if candidate_relations and random.random() < self.prob_relation_stacked:
                if random.random() < self.prob_relation_stacked_any:
                    relation.multi_rel_names = []
                else:
                    num_cand = min(
                        len(candidate_relations),
                        self.relations_max_relation_stacked - 1,
                    )
                    num_cand = random.randint(1, num_cand)
                    relation.multi_rel_names = random.sample(
                        candidate_relations, k=num_cand
                    )
                relation.multi_rel = True
                stacked_rel_num += 1

        return True

    def _pick_node_relations_classes(self, graph):
        is_valid_pick = self._pick_node_class(graph.root_node)
        if not is_valid_pick:
            return False

        for relation in graph.root_node.relations:
            is_valid_pick = (
                is_valid_pick
                and self._pick_recursive_relations_node_classes(
                    relation, graph.root_node, graph
                )
            )

        if graph.loop_relation:
            is_valid_pick = is_valid_pick and self._pick_loop_node_relation(graph)

        hop_rel = self._get_hop_relation(graph)
        if hop_rel:
            if random.random() >= self.prob_hop_relation_has_name:
                hop_rel.name = None

        if (
            self.relations_max_query_stacked > 0
            and self.prob_relation_stacked > 0
            and not hop_rel
        ):
            is_valid_pick = is_valid_pick and self._pick_multi_rel_relations(graph)

        is_valid_pick = is_valid_pick and self._check_if_above_max_parallel_relations(
            graph.root_node, None
        )
        is_valid_pick = is_valid_pick and self._check_if_above_max_nodes_relations(
            graph
        )

        is_valid_pick = is_valid_pick and self._check_if_force_classes_relations(graph)

        return is_valid_pick

    def _prepare_ungrounded_query_graph_to_be_run(self, graph, combos):
        answers = graph.answers
        aggregators = [i.aggregators for i in graph.nodes]
        relation_aggregators = [i.aggregators for i in graph.relations]
        node_properties = [i.properties for i in graph.nodes]
        rel_properties = [i.properties for i in graph.relations]

        answers_ids = set()
        relation_answers_ids = set()
        for combo in combos:
            # answers
            for a in combo[2]:
                if a[3]:
                    relation_answers_ids.add(a[0])
                else:
                    answers_ids.add(a[0])
            # node_p
            for p in combo[0]:
                answers_ids.add(p)
            # rel_p
            for p in combo[1]:
                relation_answers_ids.add(p)
        for i, n in zip(aggregators, graph.nodes):
            for _ in i:
                answers_ids.add(n.id)
        for i, r in zip(relation_aggregators, graph.relations):
            for _ in i:
                relation_answers_ids.add(r.id)

        graph.answers = [Answer(i) for i in answers_ids]
        rel_answers = [Answer(i) for i in relation_answers_ids]
        for i in rel_answers:
            i.relation_answer = True
        graph.answers += rel_answers
        for node in graph.nodes:
            node.properties = []
            node.aggregators = []
        for rel in graph.relations:
            rel.properties = []
            rel.aggregators = []

        return {
            "answers": answers,
            "aggregators": aggregators,
            "rel_aggregators": relation_aggregators,
            "node_properties": node_properties,
            "rel_properties": rel_properties,
        }

    def _is_duplicate_property_candidate(
        self, prop, value, datatype, component, component_datatype, properties
    ):
        for p in properties:
            if (
                p.name == prop
                and p.value == value
                and p.datatype == datatype
                and p.component == component
                and p.component_datatype == component_datatype
            ):
                return True
        return False

    def _cast_value_if_necessary(
        self, prop, value, datatype, node_class, is_rel_property
    ):
        if is_rel_property:
            label = node_class["name"]
            domain_class = node_class["domain"]
            range_class = node_class["range"]
            rel_type = next(
                (
                    rel
                    for rel in self.relations
                    if rel.get("label") == label
                    and rel.get("domain") == domain_class
                    and rel.get("range") == range_class
                ),
                None,
            )
            if not rel_type:
                rel_type = next(
                    (
                        rel
                        for rel in self.relations
                        if rel.get("label") == label
                        and rel.get("domain") == range_class
                        and rel.get("range") == domain_class
                    ),
                )
            if not rel_type:
                return value
            if not prop in rel_type["properties"]:
                return value
            casting = rel_type["properties"][prop].get("casting", False)
        else:
            if (
                not node_class in self.classes
                or not prop in self.classes[node_class]["properties"]
            ):
                return value
            casting = self.classes[node_class]["properties"][prop].get("casting", False)
        if casting:
            if datatype.startswith("LIST["):
                datatype = datatype[5:-1]
            # THIS CASTING OF DATES DOES WORK, LATER IN QUERY NEED APOC FOR CUSTOM FORMAT
            # if datatype in DATATYPES_WITH_COMPONENTS:
            #     value = datetime.strptime(
            #         value, casting
            #     )  # e.g. %d/%m/%Y for 19/01/2015
            #     if datatype == "DATE":
            #         value = neo4j.time.Date(value.year, value.month, value.day)
            #     elif datatype == "TIME":
            #         value = neo4j.time.Time(value.hour, value.minute, value.second)
            #     elif datatype == "DATETIME":
            #         value = neo4j.time.DateTime(
            #             value.year,
            #             value.month,
            #             value.day,
            #             value.hour,
            #             value.minute,
            #             value.second,
            #             tzinfo=value.tzinfo,
            #         )
            #     elif datatype == "LOCALDATETIME":
            #         value = neo4j.time.DateTime(
            #             value.year,
            #             value.month,
            #             value.day,
            #             value.hour,
            #             value.minute,
            #             value.second,
            #         )

            if datatype == "INTEGER":
                value = int(value)
            elif datatype == "FLOAT":
                value = float(value)
            else:
                raise ValueError(
                    f"Error type for casting {datatype} of property: {prop}"
                )
        return value

    def _is_duplicate_answer(
        self, a, b, a_ignore_outer_aggr=False, b_ignore_order_aggr=False
    ):
        if (
            a.node_id == b.node_id
            and a.name == b.name
            and a.aggregator_name == b.aggregator_name
            and a.outer_aggregator_name == b.outer_aggregator_name
            and a.relation_answer == b.relation_answer
            and a.component == b.component
        ):
            return True
        if a_ignore_outer_aggr:
            if (
                a.node_id == b.node_id
                and a.name == b.name
                and a.aggregator_name == b.aggregator_name
                and a.relation_answer == b.relation_answer
                and a.component == b.component
            ):
                return True
        if b_ignore_order_aggr:
            if b.aggregator_name and b.aggregator_name in ("MIN", "MAX"):
                if (
                    a.node_id == b.node_id
                    and a.name == b.name
                    and a.relation_answer == b.relation_answer
                    and a.component == b.component
                ):
                    return True

        return False

    def _adjust_comparable_constraint_value(self, value, constraint, datatype):
        if datatype in ("INTEGER", "FLOAT"):
            max_delta = abs(value) * self.scale_number_max_percentage / 100
            if datatype == "FLOAT":
                min_delta = max_delta * 0.01
                delta = random.uniform(min_delta, max_delta)
            elif datatype == "INTEGER":
                delta = random.randint(1, max(1, int(round(max_delta))))

            if constraint in ("<", "<="):
                new_value = value + delta
            else:
                new_value = value - delta

            if value > 0 and new_value < 0:
                new_value = value

            if datatype == "INTEGER":
                new_value = int(new_value)
                # TODO round to nice numbers if possible e.g 2354 to 2000 or 2300

            if datatype == "FLOAT" and self.scale_float_smart_round:
                # Smart rounding based on original input precision
                def smart_round(new_value, original_value):
                    if float(original_value).is_integer():
                        return int(round(new_value))
                    s = str(original_value)
                    if "." in s:
                        decimals = len(s.split(".")[1])
                    else:
                        decimals = 0
                    return round(new_value, decimals)

                rounded_value = smart_round(new_value, value)
                if constraint in ("<", "<=") and rounded_value > value:
                    new_value = rounded_value
                elif constraint in (">", ">=") and rounded_value < value:
                    new_value = rounded_value
            return new_value

        elif datatype in ("DATE", "DATETIME", "LOCALDATETIME"):
            if datatype == "DATE":
                value_date = date.fromisoformat(value)
            elif datatype == "DATETIME":
                date_part, frac = value.split(".")
                microseconds = frac[:6] + frac[9:]  # keep 6 digits, then timezone
                fixed = date_part + "." + microseconds
                value_date = datetime.fromisoformat(fixed)
                if self.grounder_datetime_reset_time:
                    value_date = value_date.replace(
                        hour=0, minute=0, second=0, microsecond=0
                    )
            else:  # LOCALDATETIME
                value_date = datetime.fromisoformat(value)
                if self.grounder_datetime_reset_time:
                    value_date = value_date.replace(
                        hour=0, minute=0, second=0, microsecond=0
                    )
            days_offset = random.randint(1, self.scale_date_max_days_offset)
            if constraint in ("<", "<="):
                new_date = value_date + timedelta(days=days_offset)
            else:
                new_date = value_date - timedelta(days=days_offset)
            return new_date.isoformat()

        elif datatype in ("TIME"):
            value_dt = datetime.fromisoformat("1970-01-01T" + value)
            if constraint in ("<", "<="):
                # Pick a random second between value and end of day
                start_sec = (
                    value_dt.hour * 3600 + value_dt.minute * 60 + value_dt.second
                )
                end_sec = 23 * 3600 + 59 * 60 + 59
                rand_sec = random.randint(start_sec, end_sec)
            else:
                # Pick a random second between start of day and value
                start_sec = 0
                end_sec = value_dt.hour * 3600 + value_dt.minute * 60 + value_dt.second
                rand_sec = random.randint(start_sec, end_sec)

            new_hours = rand_sec // 3600
            rand_sec %= 3600
            new_minutes = rand_sec // 60
            new_seconds = rand_sec % 60
            new_time = time(new_hours, new_minutes, new_seconds)
            return new_time.isoformat()
        elif datatype in ("DURATION"):
            value = iso_to_neo4j_duration(value)
            are_nanoseconds_zero = value.nanoseconds == 0
            value = value.days * 86400 + value.seconds + value.nanoseconds / 1e9

            max_delta = value * self.scale_number_max_percentage / 100
            min_delta = max_delta * 0.01
            delta = random.uniform(min_delta, max_delta)

            if constraint in ("<", "<="):
                new_value = value + delta
            else:
                new_value = value - delta

            if value > 0 and new_value < 0:
                new_value = value

            seconds = int(new_value)
            if are_nanoseconds_zero:
                nanoseconds = 0
            else:
                nanoseconds = int((new_value - seconds) * 1e9)
            value = neo4j.time.Duration(seconds=seconds, nanoseconds=nanoseconds)
            return str(value)

        else:
            raise ValueError(
                f"Adjusting datatype value not comparably adjustable: {datatype}"
            )

    def _adjust_string_matchable_constraint_value(self, value, constraint):
        words = value.split()
        if constraint == "STARTS WITH":
            if (
                len(words) > 1
                and random.random() < self.prob_constraint_starts_with_full_word
            ):
                return words[0]  # Take the first word
            else:
                # Take the first 1, 2, or 3 letters of the first word
                first_word = words[0]
                num_chars = random.choices([1, 2, 3], weights=[0.6, 0.2, 0.2], k=1)[0]
                return first_word[: min(num_chars, len(first_word))]

        elif constraint == "ENDS WITH":
            if (
                len(words) > 1
                and random.random() < self.prob_constraint_ends_with_full_word
            ):
                return words[-1]  # Take the last word
            else:
                # Take the last 1, 2, or 3 letters of the last word
                last_word = words[-1]
                num_chars = random.choices([1, 2, 3], weights=[0.6, 0.2, 0.2], k=1)[0]
                return last_word[-min(num_chars, len(last_word)) :]

        elif constraint == "CONTAINS":
            if len(words) > 1 and random.choice([True, False]):
                # Take a random word
                return random.choice(words)
            else:  # This should not happen since we force contains to be possible only with multiple words
                # Pick 1, 2, or 3 random adjacent letters from the string
                num_chars = random.choices(
                    [1, 2, 3, 4, 5], weights=[0.2, 0.2, 0.2, 0.2, 0.2], k=1
                )[0]
                substring_length = min(num_chars, len(value))
                start_index = random.randint(0, len(value) - substring_length)
                return value[start_index : start_index + substring_length]

        else:
            raise ValueError(
                f"Adjusting string matchable value constraint not supported: {constraint}"
            )

    def pick_property_component(self, value, datatype):
        if datatype == "DATE":
            c = random.choices(
                ["year", "month", "day"],
                weights=[
                    self.prob_prop_component_date_year,
                    self.prob_prop_component_date_month,
                    self.prob_prop_component_date_day,
                ],
                k=1,
            )[0]
            if c == "year":
                return c, value.year, "INTEGER"
            elif c == "month":
                return c, value.month, "INTEGER"
            elif c == "day":
                return c, value.day, "INTEGER"

        elif datatype == "TIME":
            c = random.choices(
                ["hour", "minute", "second", "microsecond"],
                weights=[
                    self.prob_prop_component_time_hour,
                    self.prob_prop_component_time_minute,
                    self.prob_prop_component_time_second,
                    self.prob_prop_component_time_microsecond,
                ],
                k=1,
            )[0]
            if c == "hour":
                return c, value.hour, "INTEGER"
            elif c == "minute":
                return c, value.minute, "INTEGER"
            elif c == "second":
                return c, value.second, "INTEGER"
            elif c == "microsecond":
                return c, value.microsecond, "INTEGER"

        elif datatype == "DATETIME":
            c = random.choices(
                ["year", "month", "day", "hour", "minute", "second", "DATE"],
                weights=[
                    self.prob_prop_component_datetime_year,
                    self.prob_prop_component_datetime_month,
                    self.prob_prop_component_datetime_day,
                    self.prob_prop_component_datetime_hour,
                    self.prob_prop_component_datetime_minute,
                    self.prob_prop_component_datetime_second,
                    self.prob_prop_component_datetime_date,
                ],
                k=1,
            )[0]
            if c == "year":
                return c, value.year, "INTEGER"
            elif c == "month":
                return c, value.month, "INTEGER"
            elif c == "day":
                return c, value.day, "INTEGER"
            elif c == "hour":
                return c, value.hour, "INTEGER"
            elif c == "minute":
                return c, value.minute, "INTEGER"
            elif c == "second":
                return c, value.second, "INTEGER"
            elif c == "DATE":
                return c, value.date(), "DATE"

        elif datatype == "LOCALDATETIME":
            c = random.choices(
                ["year", "month", "day", "hour", "minute", "second"],
                weights=[
                    self.prob_prop_component_localdatetime_year,
                    self.prob_prop_component_localdatetime_month,
                    self.prob_prop_component_localdatetime_day,
                    self.prob_prop_component_localdatetime_hour,
                    self.prob_prop_component_localdatetime_minute,
                    self.prob_prop_component_localdatetime_second,
                ],
                k=1,
            )[0]
            if c == "year":
                return c, value.year, "INTEGER"
            elif c == "month":
                return c, value.month, "INTEGER"
            elif c == "day":
                return c, value.day, "INTEGER"
            elif c == "hour":
                return c, value.hour, "INTEGER"
            elif c == "minute":
                return c, value.minute, "INTEGER"
            elif c == "second":
                return c, value.second, "INTEGER"

        elif datatype == "POINT":
            point_x = "x"
            point_y = "y"
            point_z = "z"
            if value.srid in (4326, 4979):
                point_x = "longitude"
                point_y = "latitude"
                point_z = "height"
            z_weight = self.prob_prop_component_point_z
            if not hasattr(value, point_z):
                z_weight = 0
            c = random.choices(
                [point_x, point_y, point_z],
                weights=[
                    self.prob_prop_component_point_x,
                    self.prob_prop_component_point_y,
                    z_weight,
                ],
                k=1,
            )[0]
            if c == point_x:
                return c, getattr(value, point_x), "FLOAT"
            elif c == "y":
                return c, getattr(value, point_y), "FLOAT"
            elif c == "z":
                return c, getattr(value, point_z), "FLOAT"

        elif datatype == "DURATION":
            components = []

            if value.months != 0:
                components.append("months")
            if value.days != 0:
                components.append("days")
            if value.seconds != 0:
                components.append("seconds")
            if value.nanoseconds != 0:
                components.append("nanoseconds")

            # fallback if all zero
            if not components:
                components = ["seconds"]

            c = random.choice(components)

            if c == "years":
                return c, value.years, "INTEGER"
            elif c == "months":
                return c, value.months, "INTEGER"
            elif c == "days":
                return c, value.days, "INTEGER"
            elif c == "hours":
                return c, value.hours, "INTEGER"
            elif c == "minutes":
                return c, value.minutes, "INTEGER"
            elif c == "seconds":
                return c, value.seconds, "INTEGER"
            elif c == "microseconds":
                return c, value.microseconds, "INTEGER"

        else:
            raise ValueError(
                f"datatype not supported for property components: {datatype}"
            )
        """
        

        elif datatype == "POINT":
            c = random.choice(["x", "y", "z"])
            if c == "x":
                return c, value.x, "FLOAT"
            elif c == "y":
                return c, value.y, "FLOAT" 
            elif c == "z":
                return c, value.z, "FLOAT" 
        """

    def _is_property_string_matchable(self, prop, node_id, graph, is_rel_property):
        if not self.use_schema_field_string_matchable:
            return True
        if is_rel_property:
            rel = graph.relations[node_id]
            label = rel.name
            domain = rel.in_node.name
            range = rel.out_node.name
            rel_type = next(
                (
                    rel
                    for rel in self.relations
                    if rel.get("label") == label
                    and rel.get("domain") == domain
                    and rel.get("range") == range
                ),
                None,
            )
            if not rel_type:
                rel_type = next(
                    (
                        rel
                        for rel in self.relations
                        if rel.get("label") == label
                        and rel.get("domain") == range
                        and rel.get("range") == domain
                    ),
                )

            return rel_type["properties"][prop].get("is_string_matchable", False)
        else:
            return self.classes[graph.nodes[node_id].name]["properties"][prop].get(
                "is_string_matchable", False
            )

    def _pick_property_and_value(
        self,
        node_id,
        result,
        graph,
        allowed_properties,
        is_count=False,
        is_rel_property=False,
        aggr_constraint=None,
    ):
        variable_name = graph.variable_name
        if is_rel_property:
            variable_name = graph.relation_variable_name
        result = result[f"{variable_name}{node_id}"]
        candidates = []
        for i in result.keys():
            if i in allowed_properties:
                candidates.append((i, result[i], allowed_properties[i]["type"]))
        if not candidates:
            return None, None, None, None, None, None

        cand = random.choice(candidates)

        prop, value, datatype = cand
        class_name = graph.nodes[node_id].name
        if is_rel_property:
            class_name = {
                "name": graph.relations[node_id].name,
                "domain": graph.relations[node_id].in_node.name,
                "range": graph.relations[node_id].out_node.name,
            }

        value = self._cast_value_if_necessary(
            prop, value, datatype, class_name, is_rel_property
        )
        value_datatype = datatype
        component = None
        component_datatype = None
        if datatype.startswith("LIST["):
            if is_count:
                value = len(value)  # TODO check if we should keep this
                datatype = "INTEGER"  # TODO check this if it's what we want
            else:
                value = random.choice(value)
                if (
                    datatype[5:-1] in DATATYPES_WITH_COMPONENTS
                    and random.random() < self.prob_property_component
                ):
                    component, component_value, component_datatype = (
                        self.pick_property_component(value, datatype[5:-1])
                    )
                    value_datatype = component_datatype
                    value = component_value
                    value = process_returned_query_value(value, value_datatype)
                else:
                    value = process_returned_query_value(value, datatype[5:-1])
        else:
            if datatype in DATATYPES_WITH_COMPONENTS and (
                random.random() < self.prob_property_component
                or (
                    datatype == "DURATION"
                    and (aggr_constraint or random.random() < 0.5)
                )  # duration has higher comp prob TODO add parameter
            ):
                component, component_value, component_datatype = (
                    self.pick_property_component(value, datatype)
                )
                value_datatype = component_datatype
                value = component_value
            value = process_returned_query_value(value, value_datatype)

        if self._is_duplicate_property_candidate(
            prop,
            value,
            datatype,
            component,
            component_datatype,
            graph.nodes[node_id].properties,
        ):
            return (
                None,
                None,
                None,
                None,
                None,
                None,
            )  # TODO if property is duplicate try another candidate instead of rejecting immediately

        if aggr_constraint:
            constraint = aggr_constraint
        else:
            constraint = "="
            if (
                value_datatype in DATATYPES_COMPARABLE
                and not self.ground_only_original_graph
            ):
                if (
                    random.random() < self.prob_comparable_constraint
                    and not value_datatype == "DURATION"
                ):
                    constraint = random.choices(
                        ("<", ">", ">=", "<="),
                        weights=[
                            self.prob_constraint_less,
                            self.prob_constraint_greater,
                            self.prob_constraint_greater_equal,
                            self.prob_constraint_less_equal,
                        ],
                        k=1,
                    )[0]
            elif (
                value_datatype in DATATYPES_STRING_MATCHABLE
                and not self.ground_only_original_graph
                and self._is_property_string_matchable(
                    prop, node_id, graph, is_rel_property
                )
            ):
                if random.random() < self.prob_string_matchable_constraint:
                    constr_list = ["STARTS WITH", "ENDS WITH", "CONTAINS"]
                    constr_prob = [
                        self.prob_constraint_starts_with,
                        self.prob_constraint_ends_with,
                        self.prob_constraint_contains,
                    ]
                    if (
                        len(value.split()) < 2
                    ):  # if only one word, do not allow CONTAINS
                        constr_list = ["STARTS WITH", "ENDS WITH"]
                        constr_prob = [
                            self.prob_constraint_starts_with,
                            self.prob_constraint_ends_with,
                        ]
                    if sum(constr_prob) > 0:
                        constraint = random.choices(
                            constr_list, weights=constr_prob, k=1
                        )[0]
                        value = self._adjust_string_matchable_constraint_value(
                            value, constraint
                        )

        if (
            constraint in CONSTRAINT_COMPARABLES
            and self.scale_comparable_constraints
            and not is_count
        ):
            value = self._adjust_comparable_constraint_value(
                value, constraint, value_datatype
            )
        return prop, value, datatype, component, component_datatype, constraint

    def _filter_properties_by_datatype(self, properties, datatypes, orderable=False):
        if orderable:
            ord_props = {
                k: v for k, v in properties.items() if v.get("orderable_string", False)
            }
        properties = {k: v for k, v in properties.items() if v.get("type") in datatypes}
        if orderable:
            properties.update(
                {k: v for k, v in ord_props.items() if k not in properties}
            )
        return properties

    def _filter_properties_by_identifier(self, properties):
        properties = {
            k: v for k, v in properties.items() if not v.get("is_identifier", False)
        }
        return properties

    def _filter_properties_by_optional_boolean_key(self, properties, key):
        properties = {k: v for k, v in properties.items() if v.get(key, False)}
        return properties

    def _filter_aggregators_property_candidates(self, aggregator_name, properties):
        if aggregator_name in ("MAX", "MIN"):
            properties = self._filter_properties_by_datatype(
                properties, DATATYPES_COMPARABLE, orderable=True
            )
            if self.use_schema_field_is_orderable:
                properties = self._filter_properties_by_optional_boolean_key(
                    properties, "is_orderable"
                )

        if aggregator_name in ("SUM"):
            properties = self._filter_properties_by_datatype(properties, DATATYPES_SUM)
        if aggregator_name == "SUM" and self.use_schema_field_is_summable:
            properties = self._filter_properties_by_optional_boolean_key(
                properties, "is_summable"
            )
        if aggregator_name in ("AVG"):
            properties = self._filter_properties_by_datatype(
                properties, DATATYPES_AVERAGE
            )
        if aggregator_name == "AVG" and self.use_schema_field_is_averageable:
            properties = self._filter_properties_by_optional_boolean_key(
                properties, "is_averageable"
            )

        # if aggregator_name in ("COUNT"):  # TODO check if count allows other datatypes
        #    properties = self._filter_properties_by_datatype(
        #        properties, DATATYPES_COUNTABLE
        #    )
        return properties

    def _filter_already_picked_answer_property_candidates(
        self,
        answers,
        node_id,
        property_candidates,
        is_rel=False,
        allow_comparables=False,
    ):
        filtered_cand = {k: v for k, v in property_candidates.items()}
        for answer in answers:
            if (
                answer.node_id == node_id
                and answer.name is not None
                and answer.relation_answer == is_rel
            ):
                if answer.name in filtered_cand:
                    if (
                        allow_comparables
                        and filtered_cand[answer.name]["type"] in DATATYPES_COMPARABLE
                    ):
                        pass
                    else:
                        del filtered_cand[answer.name]

        return filtered_cand

    def _filter_already_picked_node_property_candidates(
        self,
        node,
        property_candidates,
        allow_comparables=False,
    ):
        filtered_cand = {k: v for k, v in property_candidates.items()}
        for prop in node.properties:
            if prop.name is not None:
                if prop.name in filtered_cand:
                    if allow_comparables and prop.constraint != "=":
                        pass
                    else:
                        del filtered_cand[prop.name]

        return filtered_cand

    def _get_limit_number(self, graph):
        limit_number = None
        if random.random() < self.aggr_max_min_top_n_prob:
            if random.random() < self.aggr_max_min_top_n_infinite_prob:
                limit_number = -1
            else:
                limit_number = random.randint(2, self.aggr_max_min_top_n_max)
            # only do it if there is no answer that has max or min or count aggregator
            for a in graph.answers:
                if a.aggregator_name in ("MAX", "MIN", "COUNT"):
                    if not a.outer_aggregator_name:
                        limit_number = None
        return limit_number

    def _pick_aggregator_property_and_value(
        self, node_id, result, aggregator, node, graph, is_rel=False
    ):
        if is_rel:
            properties = self._get_relation_property_candidates(graph, node_id)
            properties = self._filter_already_picked_node_property_candidates(
                graph.relations[node_id], properties, allow_comparables=True
            )
        else:
            properties = self.classes[node.name]["properties"]
            properties = self._filter_already_picked_node_property_candidates(
                graph.nodes[node_id], properties, allow_comparables=True
            )
        properties = self._filter_aggregators_property_candidates(
            aggregator.name, properties
        )

        if aggregator.name in ("SUM", "AVG"):
            properties = self._filter_already_picked_answer_property_candidates(
                graph.answers,
                node_id,
                properties,
                is_rel=is_rel,
                allow_comparables=False,
            )

        limit_number = None
        if aggregator.name in ("MIN", "MAX") and self.aggr_max_min_top_n:
            limit_number = self._get_limit_number(graph)

        (
            prop,
            value,
            datatype,
            comp,
            comp_datatype,
            constraint,
        ) = self._pick_property_and_value(
            node_id,
            result,
            graph,
            allowed_properties=properties,
            is_count=aggregator.name == "COUNT",
            aggr_constraint=aggregator.property.constraint,
            is_rel_property=is_rel,
        )

        return prop, value, datatype, comp, comp_datatype, constraint, limit_number

    def _get_relation_property_candidates(self, graph, relation_id):
        rel = graph.relations[relation_id]
        label = rel.name
        domain = rel.in_node.name
        range = rel.out_node.name
        rel_type = next(
            (
                rel
                for rel in self.relations
                if rel.get("label") == label
                and rel.get("domain") == domain
                and rel.get("range") == range
            ),
            None,
        )
        if not rel_type:
            rel_type = next(
                (
                    rel
                    for rel in self.relations
                    if rel.get("label") == label
                    and rel.get("domain") == range
                    and rel.get("range") == domain
                )
            )
        return rel_type["properties"]

    def _ground_count_aggregators(self, graph, count_aggrs, is_rel=False):
        # If there is a count aggregator, we choose here it's property value (which must be an int)
        query_writer = CypherBaseGraphWriter(
            graph, classes=self.classes, relations=self.relations
        )
        cypher_query = query_writer.get_graph_query_lines(graph)

        ret_line = "RETURN x0, "  # TODO check if we keep x0 here
        aggrs = []
        for node, aggr in count_aggrs:
            if is_rel:
                agg_line = f"COUNT(DISTINCT {graph.relation_variable_name}{node.id}"
            else:
                agg_line = f"COUNT(DISTINCT {graph.variable_name}{node.id}"
            if aggr.property.name:
                agg_line += f".{aggr.property.name}"
            agg_line += ")"
            aggrs.append((aggr, agg_line, node))
            ret_line += f"{agg_line}, "
        ret_line = ret_line.removesuffix(", ")

        cypher_query = [
            i
            for i in cypher_query
            if not i.startswith("WITH")
            and not i.startswith("WHERE")
            and not i.startswith("ORDER BY")
            and not i.startswith("LIMIT")
        ]
        cypher_query = "\n".join(
            [ret_line if i.startswith("RETURN") else i for i in cypher_query]
        )
        cypher_query = cypher_query.strip()

        try:
            cypher_query = self._get_query_with_limit_offset(
                cypher_query, graph.variable_name
            )
            results = self._execute_query(cypher_query)
        except Exception as e:
            # TODO remove this print exception
            print(e)
            results = []

        if not results:
            return False

        res = random.choice(results)
        for aggr, aggr_line, node in aggrs:
            value = res[aggr_line]
            if aggr.property.constraint in CONSTRAINT_COMPARABLES:
                value = self._adjust_comparable_constraint_value(
                    value, aggr.property.constraint, "INTEGER"
                )
                if value == 0:  # do not want count>0 (existence) or count<0
                    value = 1
            aggr.property.value = value
            aggr.property.datatype = "INTEGER"
            if aggr.outer_aggregator_name and aggr.outer_aggregator_name in (
                "MIN",
                "MAX",
            ):
                aggr.limit_number = self._get_limit_number(graph)
                if (
                    random.random() < self.prob_nested_order_aggr_no_constraint
                    or aggr.property.constraint == "="
                ):
                    aggr.property.value = None
            if aggr.is_returned_answer:
                self._add_aggregator_to_answer(aggr, graph, node)

        return True

    def are_comparable_constraints_compatible(self, c1, v1, d1, c2, v2, d2):
        if d1 in ("DATE", "TIME", "DATETIME", "LOCALDATETIME"):
            v1 = dateutilparser.parse(v1)
        if d2 in ("DATE", "TIME", "DATETIME", "LOCALDATETIME"):
            v2 = dateutilparser.parse(v2)
        if d1 == "DURATION":
            v1 = iso_to_neo4j_duration(v1)
            days = getattr(v1, "days", 0)
            v1 = days * 86400 + v1.seconds + v1.nanoseconds / 1e9
        if d2 == "DURATION":
            v2 = iso_to_neo4j_duration(v2)
            days = getattr(v2, "days", 0)
            v2 = days * 86400 + v2.seconds + v2.nanoseconds / 1e9

        if c1 == "<" and c2 in (">", ">="):
            return v1 > v2
        if c1 == "<" and c2 in ("<", "<="):
            return False

        if c1 == ">" and c2 in ("<", "<="):
            return v2 > v1
        if c1 == ">" and c2 in (">", ">="):
            return False

        if c1 == "<=" and c2 == ">":
            return v1 > v2
        if c1 == "<=" and c2 == ">=":
            return v1 >= v2
        if c1 == "<=" and c2 in ("<", "<="):
            return False

        if c1 == ">=" and c2 == "<":
            return v2 > v1
        if c1 == ">=" and c2 == "<=":
            return v2 >= v1
        if c1 == ">=" and c2 in (">", ">="):
            return False

        raise ValueError(
            "in are_comparable_constraints_compatible unknown constraint combination"
        )

    def _filter_properties_conflicting_constraints(self, properties):
        if len(properties) < 2:
            return properties

        filtered_props = properties[:1]
        properties = properties[1:]
        for p in properties:
            is_conflict = False
            p_constraint = p.constraint
            if p.negation:
                if p_constraint.startswith(">"):
                    p_constraint = "<" + p_constraint[1:]
                elif p_constraint.startswith("<"):
                    p_constraint = ">" + p_constraint[1:]
            for fp in filtered_props:
                fp_constraint = fp.constraint
                if fp.negation:
                    if fp_constraint.startswith(">"):
                        fp_constraint = "<" + fp_constraint[1:]
                    elif fp_constraint.startswith("<"):
                        fp_constraint = ">" + fp_constraint[1:]
                time_c_type = ("DATE", "TIME", "DATETIME", "LOCALDATETIME")
                if p.name == fp.name:
                    if (p.component and not fp.component) or (
                        fp.component and not p.component
                    ):
                        is_conflict = True
                    elif (
                        p.component
                        and fp.component
                        and (
                            (
                                p.component_datatype in time_c_type
                                and fp.component_datatype not in time_c_type
                            )
                            or (
                                p.component_datatype not in time_c_type
                                and fp.component_datatype in time_c_type
                            )
                        )
                    ):
                        is_conflict = True
                    elif p_constraint == "=" or fp_constraint == "=":
                        is_conflict = True
                    elif p_constraint == fp_constraint:
                        if p_constraint in (
                            "STARTS WITH",
                            "ENDS WITH",
                            "<",
                            ">",
                            ">=",
                            "<=",
                        ):
                            is_conflict = True
                        if p_constraint == "CONTAINS":
                            if p.value == fp.value:
                                is_conflict = True
                    elif p_constraint != fp_constraint:
                        if p_constraint in ("<", ">", "<=", ">=") and fp_constraint in (
                            "<",
                            ">",
                            "<=",
                            ">=",
                        ):
                            p_dt = p.component_datatype if p.component else p.datatype
                            fp_dt = (
                                fp.component_datatype if fp.component else fp.datatype
                            )
                            if not self.are_comparable_constraints_compatible(
                                p_constraint,
                                p.value,
                                p_dt,
                                fp_constraint,
                                fp.value,
                                fp_dt,
                            ):
                                is_conflict = True
            if not is_conflict:
                filtered_props.append(p)
        return filtered_props

    def _filter_conflicting_constraints(self, graph):
        for node in graph.nodes:
            props = node.properties
            node.properties = self._filter_properties_conflicting_constraints(props)
        for relation in graph.relations:
            props = relation.properties
            relation.properties = self._filter_properties_conflicting_constraints(props)

    def _check_property_ans_aggr_constraints_validity(self, graph):
        # False: if constrained node prop with = constraint is also in answer
        # the above is ok only if constraint is different from =
        # the grounder avoid that already for non comparable datatypes properties. But for properties with comparable datatypes
        # he does not avoid it because it does not know which constraint will be chosen (due to the way code is structured)
        for answer in graph.answers:
            if answer.name is not None:
                if answer.relation_answer:
                    props = next(
                        rel for rel in graph.relations if rel.id == answer.node_id
                    )
                    props = props.properties
                else:
                    props = next(
                        node for node in graph.nodes if node.id == answer.node_id
                    )
                    props = props.properties

                for prop in props:
                    if prop.name is not None:
                        if prop.name == answer.name and prop.constraint == "=":
                            return False

        # We should also check the same count aggregator properties and the respective node since it has a different grounding process
        # While we are at it let's check for any aggregator even though for the others it should not happen
        for node in graph.nodes:
            for aggr in node.aggregators:
                for prop in node.properties:
                    if prop.name is not None:
                        if (
                            aggr.property.name == prop.name
                            and aggr.property.constraint == "="
                        ):
                            return False

        for relation in graph.relations:
            for aggr in relation.aggregators:
                for prop in relation.properties:
                    if prop.name is not None:
                        if (
                            aggr.property.name == prop.name
                            and aggr.property.constraint == "="
                        ):
                            return False

        return True

    def _add_aggregator_to_answer(self, aggregator, graph, node):
        agg_ans = Answer(node.id)
        agg_ans.name = aggregator.property.name
        agg_ans.aggregator_name = aggregator.name
        agg_ans.outer_aggregator_name = aggregator.outer_aggregator_name
        agg_ans.relation_answer = aggregator.relation_aggr
        agg_ans.component = aggregator.property.component
        agg_ans.outer_aggregator_target_node_id = (
            self.pick_answer_aggregator_target_node_id(graph, agg_ans)
        )
        # check that there is no equivalent answer
        for ans in graph.answers:
            if self._is_duplicate_answer(
                ans, agg_ans, a_ignore_outer_aggr=True, b_ignore_order_aggr=True
            ):
                return
        graph.answers.append(agg_ans)

    def pick_answer_aggregator_target_node_id(self, graph, answer):
        if answer.relation_answer:
            rel = graph.relations[answer.node_id]
            node_id = random.choice([rel.in_node.id, rel.out_node.id])
            return node_id
        else:
            node = graph.nodes[answer.node_id]
            rels = node.relations
            if not rels:
                return None
            rel = random.choice(rels)
            dest_node = get_opposite_relation_node(rel, node)
            return dest_node.id
        return None

    def _get_is_relation_countable(self, graph, relation_id):
        if not self.use_schema_field_relation_is_countable:
            return True

        rel = graph.relations[relation_id]
        label = rel.name
        domain = rel.in_node.name
        range = rel.out_node.name
        rel_type = next(
            (
                rel
                for rel in self.relations
                if rel.get("label") == label
                and rel.get("domain") == domain
                and rel.get("range") == range
            ),
            None,
        )
        if not rel_type:
            rel_type = next(
                (
                    rel
                    for rel in self.relations
                    if rel.get("label") == label
                    and rel.get("domain") == range
                    and rel.get("range") == domain
                )
            )

        return rel_type.get("is_countable", False)

    def _get_is_null_property(self, node, prop_name, graph, is_rel=False):
        is_null = False
        negation = False

        if is_rel:
            properties = self._get_relation_property_candidates(graph, node.id)
            prop_info = properties[prop_name]
        else:
            prop_info = self.classes[node.name]["properties"][prop_name]

        is_nullable = prop_info.get("is_nullable", False)
        is_nullable_not = prop_info.get("is_nullable_not", False)

        if is_nullable or is_nullable_not:
            is_null = random.random() < self.prob_is_nullable_constraint

            if is_null:
                if is_nullable and is_nullable_not:
                    negation = random.random() < 0.5
                else:
                    negation = is_nullable_not

        return is_null, negation

    def _add_and_ground_elements(self, result, graph, infos):
        graph.answers = []
        for answer in infos["answers"]:
            if (
                answer.relation_answer
                and answer.aggregator_name
                and answer.aggregator_name == "COUNT"
            ):
                if not self._get_is_relation_countable(graph, answer.node_id):
                    return False
            if (
                answer.aggregator_name
                and answer.outer_aggregator_name
                and answer.outer_aggregator_name in ("SUM", "AVG")
            ):
                atnid = self.pick_answer_aggregator_target_node_id(graph, answer)
                if not atnid:
                    return False
                answer.outer_aggregator_target_node_id = atnid
            if answer.name is not None:
                if answer.relation_answer:
                    if graph.relations[answer.node_id].multi_rel:
                        return False
                    property_candidates = self._get_relation_property_candidates(
                        graph, answer.node_id
                    )
                else:
                    property_candidates = self.classes[
                        graph.nodes[answer.node_id].name
                    ]["properties"]
                if answer.aggregator_name:
                    property_candidates = self._filter_aggregators_property_candidates(
                        answer.aggregator_name, property_candidates
                    )

                property_candidates = (
                    self._filter_already_picked_answer_property_candidates(
                        infos["answers"],
                        answer.node_id,
                        property_candidates,
                        is_rel=answer.relation_answer,
                        allow_comparables=False,
                    )
                )

                prop, _, datatype, comp, _, _ = self._pick_property_and_value(
                    answer.node_id,
                    result,
                    graph,
                    property_candidates,
                    is_rel_property=answer.relation_answer,
                )
                if not datatype:
                    return False
                answer.name = prop
                # TODO add probability answer component
                answer.component = comp
            graph.answers.append(answer)

        for node, node_props in zip(graph.nodes, infos["node_properties"]):
            for node_prop in node_props:
                if node_prop.name is not None:
                    prop_candidates = self.classes[node.name]["properties"]
                    prop_candidates = (
                        self._filter_already_picked_answer_property_candidates(
                            graph.answers,
                            node.id,
                            prop_candidates,
                            is_rel=False,
                            allow_comparables=True,
                        )
                    )
                    if node_prop.constraint in CONSTRAINT_COMPARABLES:
                        prop_candidates = self._filter_properties_by_datatype(
                            prop_candidates, DATATYPES_COMPARABLE
                        )
                    if node_prop.constraint in CONSTRAINT_STRING_MATCHING:
                        prop_candidates = self._filter_properties_by_datatype(
                            prop_candidates, DATATYPES_STRING_MATCHABLE
                        )
                    if (
                        (
                            not node.is_edge_node
                            and self.identifier_property_only_in_edge_node
                            and not (
                                node.id == 0 and len(graph.nodes) == 1
                            )  # allows identifier if single node query
                        )
                        or len(  # also if multiple prop same node, do not ground identifier property
                            node_props
                        )
                        > 1
                        or (
                            self.no_identifier_property_in_answer_node
                            and node.id in [i.node_id for i in graph.answers]
                            and not (
                                node.id == 0 and len(graph.nodes) == 1
                            )  # allows identifier if single node query even if in answer
                        )
                        or (
                            node.id
                            in [i.node_id for i in graph.answers if i.aggregator_name]
                        )
                        or (len(infos["aggregators"][node.id]) > 0)
                    ):
                        prop_candidates = self._filter_properties_by_identifier(
                            prop_candidates
                        )
                    prop, value, datatype, comp, comp_datatype, constraint = (
                        self._pick_property_and_value(
                            node.id, result, graph, prop_candidates
                        )
                    )
                    if not datatype:
                        return False
                    node_prop.name = prop
                    node_prop.value = value
                    node_prop.datatype = datatype
                    node_prop.constraint = constraint
                    node_prop.component = comp
                    node_prop.component_datatype = comp_datatype
                    node_prop.negation = random.random() < self.prob_constraint_negation
                    is_n, is_n_neg = self._get_is_null_property(
                        node, prop, graph, is_rel=False
                    )
                    if is_n:
                        node_prop.is_null = is_n
                        node_prop.negation = is_n_neg
                node.properties.append(node_prop)

        count_aggrs = []
        for node, node_aggrs in zip(graph.nodes, infos["aggregators"]):
            for node_aggr in node_aggrs:
                if node_aggr.name == "COUNT":
                    count_aggrs.append((node, node_aggr))
                if node_aggr.property.name is not None:
                    prop, value, datatype, comp, comp_datatype, _, lim_n = (
                        self._pick_aggregator_property_and_value(
                            node.id, result, node_aggr, node, graph
                        )
                    )
                    if not datatype:
                        return False
                    node_aggr.property.name = prop
                    node_aggr.property.value = value
                    node_aggr.property.datatype = datatype
                    node_aggr.property.component = comp
                    node_aggr.property.component_datatype = comp_datatype
                    node_aggr.limit_number = lim_n

                node.aggregators.append(node_aggr)
                if (
                    node_aggr.outer_aggregator_name
                    and node_aggr.outer_aggregator_name in ("MIN", "MAX")
                ):
                    node_aggr.limit_number = self._get_limit_number(graph)
                    if (
                        random.random() < self.prob_nested_order_aggr_no_constraint
                        or node_aggr.property.constraint == "="
                    ):
                        node_aggr.property.value = None
                if node_aggr.is_returned_answer and not node_aggr.name == "COUNT":
                    self._add_aggregator_to_answer(node_aggr, graph, node)

        for relation, relation_props in zip(graph.relations, infos["rel_properties"]):
            for rel_prop in relation_props:
                if relation.multi_rel:
                    return False
                if rel_prop.name is not None:
                    property_candidates = self._get_relation_property_candidates(
                        graph, relation.id
                    )
                    property_candidates = (
                        self._filter_already_picked_answer_property_candidates(
                            graph.answers,
                            relation.id,
                            property_candidates,
                            is_rel=True,
                            allow_comparables=True,
                        )
                    )
                    prop, value, datatype, comp, comp_datatype, constraint = (
                        self._pick_property_and_value(
                            relation.id,
                            result,
                            graph,
                            property_candidates,
                            is_rel_property=True,
                        )
                    )
                    if not datatype:
                        return False
                    rel_prop.name = prop
                    rel_prop.value = value
                    rel_prop.datatype = datatype
                    rel_prop.constraint = constraint
                    rel_prop.component = comp
                    rel_prop.component_datatype = comp_datatype
                    rel_prop.negation = random.random() < self.prob_constraint_negation
                    is_n, is_n_neg = self._get_is_null_property(
                        relation, prop, graph, is_rel=True
                    )
                    if is_n:
                        rel_prop.is_null = is_n
                        rel_prop.negation = is_n_neg
                relation.properties.append(rel_prop)

        count_aggrs_rel = []
        for relation, relation_aggrs in zip(graph.relations, infos["rel_aggregators"]):
            for rel_aggr in relation_aggrs:
                if rel_aggr.name == "COUNT":
                    count_aggrs.append((relation, rel_aggr))
                if rel_aggr.property.name is not None:
                    prop, value, datatype, comp, comp_datatype, _, lim_n = (
                        self._pick_aggregator_property_and_value(
                            relation.id, result, rel_aggr, relation, graph, is_rel=True
                        )
                    )
                    if not datatype:
                        return False
                    rel_aggr.property.name = prop
                    rel_aggr.property.value = value
                    rel_aggr.property.datatype = datatype
                    rel_aggr.property.component = comp
                    rel_aggr.property.component_datatype = comp_datatype
                    rel_aggr.limit_number = lim_n

                relation.aggregators.append(rel_aggr)
                if (
                    rel_aggr.outer_aggregator_name
                    and rel_aggr.outer_aggregator_name in ("MIN", "MAX")
                ):
                    rel_aggr.limit_number = self._get_limit_number(graph)
                    if (
                        random.random() < self.prob_nested_order_aggr_no_constraint
                        or rel_aggr.property.constraint == "="
                    ):
                        rel_aggr.property.value = None
                if rel_aggr.is_returned_answer and not rel_aggr.name == "COUNT":
                    self._add_aggregator_to_answer(rel_aggr, graph, relation)

        if count_aggrs:
            valid = self._ground_count_aggregators(graph, count_aggrs)
            if not valid:
                return valid

        if count_aggrs_rel:
            valid = self._ground_count_aggregators(graph, count_aggrs_rel, is_rel=True)
            if not valid:
                return valid

        self._filter_conflicting_constraints(graph)

        valid = self._check_property_ans_aggr_constraints_validity(graph)
        if not valid:
            return False

        return True

    def _is_edge_node_with_count_answer_optional_match(self, node, graph):
        # true if the node is an edge node and there is an answer on it with
        # count aggregator and no outer aggregator and also no other answer with aggregator
        # and also more than one answer
        if not node.is_edge_node:
            return False

        if len(graph.answers) < 2:
            return False

        found_answer_count_node = False
        found_other_answer_aggregator = False

        for ans in graph.answers:
            if ans.node_id == node.id:
                if ans.aggregator_name and ans.aggregator_name == "COUNT":
                    if not ans.outer_aggregator_name:
                        found_answer_count_node = True
                    else:
                        found_other_answer_aggregator = True
                elif ans.aggregator_name:
                    found_other_answer_aggregator = True
            else:
                if ans.aggregator_name:
                    found_other_answer_aggregator = True

        if found_answer_count_node and not found_other_answer_aggregator:
            return True

        return False

    def _pick_group_by_answer(self, graph):
        candidates = []
        is_aggregator = False
        for node in graph.nodes:
            if node.aggregators:  # TODO this can be relaxed
                return False, candidates
        for relation in graph.relations:
            if relation.aggregators:  # TODO this can be relaxed
                return False, candidates

        for a in graph.answers:
            if a.aggregator_name and a.aggregator_name in ("COUNT", "SUM", "AVG"):
                is_aggregator = True
            if a.name and not a.aggregator_name and not a.relation_answer:
                datatype = self.classes[graph.nodes[a.node_id].name]["properties"][
                    a.name
                ]["type"]
                if datatype == "STRING":
                    candidates.append(a)
        if not candidates:
            is_aggregator = False
        return is_aggregator, candidates

    def _pick_limit_return_number(self, graph):
        for answer in graph.answers:
            if answer.aggregator_name and answer.aggregator_name in ("MIN", "MAX"):
                return False, None
            if answer.outer_aggregator_name and answer.outer_aggregator_name in (
                "MIN",
                "MAX",
            ):
                return False, None
            if answer.group_by:
                return False, None

        for node in graph.nodes:
            for aggregator in node.aggregators:
                if aggregator.name in ("MIN", "MAX"):
                    return False, None
                if (
                    aggregator.outer_aggregator_name
                    and aggregator.outer_aggregator_name in ("MIN", "MAX")
                ):
                    return False, None

        for relation in graph.relations:
            for aggregator in relation.aggregators:
                if aggregator.name in ("MIN", "MAX"):
                    return False, None
                if (
                    aggregator.outer_aggregator_name
                    and aggregator.outer_aggregator_name in ("MIN", "MAX")
                ):
                    return False, None

        return True, random.randint(1, self.limit_answer_max)

    def _ground_additional_graph_params(self, result, graph):
        # add optional match for count nodes if needed
        # right now only for edge nodes with specific condition
        for node in graph.nodes:
            if self._is_edge_node_with_count_answer_optional_match(node, graph):
                if random.random() < self.prob_count_optional_match:
                    node.relations[0].optional_match = (
                        True  # assume edge node so only one rel
                    )

        # add grouped by property if possible
        # there must be a count/sum/avg aggregator answer and a prop answer with string type
        if random.random() < self.prob_group_by_prop_answer:
            conditions_are_satisfied, candidates = self._pick_group_by_answer(graph)
            if conditions_are_satisfied:
                ans = random.choice(candidates)
                ans.group_by = True

        # Add limit to query
        if random.random() < self.prob_limit_answer:
            conditions_are_satisfied, limit_number = self._pick_limit_return_number(
                graph
            )
            if conditions_are_satisfied:
                graph.limit_return = limit_number

        return True

    def ground_graph(self, graph):
        self.ungrounded_graph = graph

        iter = 0
        grounded = False
        grounded_graphs = []
        while iter < self.max_iterations and not grounded:
            iter += 1
            graph = copy.deepcopy(self.ungrounded_graph)

            combos = self._get_to_ground_combos(graph)
            if not combos:
                continue

            iter_pick_class = 0
            is_valid = False
            while iter_pick_class < self.pick_classes_max_iterations and not is_valid:
                iter_pick_class += 1
                is_valid = self._pick_node_relations_classes(graph)
                if not is_valid:
                    self._reset_multi_rel(graph)
            if not is_valid:
                continue

            edited_information = self._prepare_ungrounded_query_graph_to_be_run(
                graph, combos
            )
            query = SingleQuery()
            query.graph = graph
            query_writer = CypherSingleQueryWriter(
                query, classes=self.classes, relations=self.relations
            )
            cypher_query = query_writer.write_query()

            try:
                cypher_query = self._get_query_with_limit_offset(
                    cypher_query, graph.variable_name
                )
                results = self._execute_query(cypher_query)
            except Exception as e:
                # TODO remove this print exception
                print(e)
                results = []

            if not results:
                continue

            informations = self._get_to_ground_informations(
                graph, combos, edited_information
            )
            for information in informations:
                res_iter = 0

                valid_ground = False
                while res_iter < self.max_res_iterations and not valid_ground:
                    res_iter += 1
                    inst_graph = copy.deepcopy(graph)
                    res = random.choice(results)
                    valid_ground = self._add_and_ground_elements(
                        res, inst_graph, information
                    )
                    if not valid_ground:
                        continue
                    valid_ground = self._ground_additional_graph_params(res, inst_graph)
                    if not valid_ground:
                        continue
                    else:
                        grounded_graphs.append(inst_graph)

            if len(grounded_graphs) > 0:
                grounded = True

        return grounded, grounded_graphs


class SingleQueryGrounder:
    def __init__(self, schema_path):
        self.config = None
        if isinstance(schema_path, BaseCypherGraphGrounder):
            self.graph_grounder = schema_path
        else:  # str
            self.graph_grounder = BaseCypherGraphGrounder(schema_path)

    def ground_query(self, query):
        grounded, graphs = self.graph_grounder.ground_graph(query.graph)
        queries = []
        if grounded:
            for i in graphs:
                q = copy.deepcopy(query)
                q.graph = i
                queries.append(q)
        self.graph_grounder.reset_constraints()
        return grounded, queries


class UnionQueryGrounder:
    def __init__(self, schema_path):
        self.config = None
        if isinstance(schema_path, BaseCypherGraphGrounder):
            self.graph_grounder = schema_path
        else:  # str
            self.graph_grounder = BaseCypherGraphGrounder(schema_path)
        self.max_iterations = max(1, int(self.graph_grounder.max_iterations / 3))

    def set_config_parameters(self, config):
        self.max_iterations = max(1, int(self.graph_grounder.max_iterations / 3))

    def _create_union_classes_constraints(self, graph):
        # TODO this does not account for multiple answers of same node_id
        constraints = {"nodes": {}, "answers": {}}
        for answer in graph.answers:
            constraints["nodes"][answer.node_id] = {
                "name": [graph.nodes[answer.node_id].name]
            }
            # if answer.name:
            #    constraints["answers"][answer.node_id] = {
            #        "name": [answer.name]
            #    }  # TODO this is not used anywhere, it can be removed I think, CHECK
        return constraints

    def _remove_redundant_answers_from_subgraphs(self, query):
        answer_nodes = set([i.node_id for i in query.return_graph.answers])
        for graph in query.graphs:
            graph.answers = [i for i in graph.answers if i.node_id in answer_nodes]

    def _ground_return_graph(self, orig_query):
        ret_graph = orig_query.return_graph
        graphs = orig_query.graphs

        tg_ret_graph = copy.deepcopy(ret_graph)

        aggregated_nodes = (
            []
        )  # TODO check if the aggregation is what we want to determine answer properties
        for gr in graphs:
            for i in range(len(gr.nodes)):
                if i >= len(aggregated_nodes):
                    aggregated_nodes.append(gr.nodes[i])
        for answer in tg_ret_graph.answers:
            tg_ret_graph.nodes[answer.node_id].name = aggregated_nodes[
                answer.node_id
            ].name

        self.graph_grounder.allow_property_answers = True
        self.graph_grounder.allow_aggregator_answers = True
        self.graph_grounder.use_same_answer_set = False
        if self.graph_grounder.ground_only_original_graph:
            combo = self.graph_grounder._get_combo_from_graph(tg_ret_graph)
        else:  # generate an answer combo
            g = min(graphs, key=lambda graph: len(graph.nodes))
            sub_ans_set_nodes = [i[0] for i in self.graph_grounder.answer_combo_set]
            self.graph_grounder.classes_constraints["answers"]["possible_node_ids"] = [
                i.id for i in g.nodes if i.id in sub_ans_set_nodes
            ]
            self.graph_grounder.classes_constraints["answers"]["possible_node_ids"] = [
                0
            ]  # we limit the final answer of the query only to node 0, removing this might crash _generate_graph_answer_combo that search for a node it that is not there
            combo = self.graph_grounder._generate_graph_answer_combo(tg_ret_graph)
            # combo = [
            #    i for i in combo if i[0] == 0
            # ]  # we limit the final answer of the query only to node 0
            combo = ((), (), combo)

            if self.graph_grounder.avoid_mix_whole_prop_answers:
                combo = self.graph_grounder._adjust_prop_whole_answer_combo(combo)

            if self.graph_grounder.avoid_return_aggregator_same_node:
                combo = self.graph_grounder._adjust_aggr_nodes_answer_combo(combo)

            combo = self.graph_grounder._adjust_nested_aggr_nodes_answer_combo(combo)

        # Here edited_information is obtained a bit convolutedly, but we only need the answers anyway
        # we put the answers from the combo into the graph and we save them. Then we put the answers
        # for whole nodes only to run the query
        tg_ret_graph.answers = []
        for c in combo[2]:
            tg_ret_graph.set_answer(
                c[0], property_name=c[1], aggregator_name=c[2], relation_answer=c[3]
            )
        edited_information = {
            "answers": tg_ret_graph.answers,
            "aggregators": [],
            "rel_aggregators": [],
            "node_properties": [],
            "rel_properties": [],
        }
        tg_ret_graph.answers = []
        ans_node_set = set()
        for c in combo[2]:
            ans_node_set.add(
                (c[0], c[3])
            )  # to avoid having multiple of the same (return x0, x0)
        for c in ans_node_set:
            tg_ret_graph.set_answer(c[0], relation_answer=c[1])

        query = UnionQuery()
        query.graphs = graphs
        query.return_graph = tg_ret_graph
        writer = CypherUnionQueryWriter(
            query,
            classes=self.graph_grounder.classes,
            relations=self.graph_grounder.relations,
        )
        cypher_query = writer.write_query()

        try:
            cypher_query = self.graph_grounder._get_query_with_limit_offset(
                cypher_query, query.graphs[0].variable_name
            )
            results = self.graph_grounder._execute_query(cypher_query)
        except Exception as e:
            # TODO remove this print exception
            print(e)
            results = []

        if not results:
            return False, tg_ret_graph

        res = random.choice(results)
        valid_ground = self.graph_grounder._add_and_ground_elements(
            res, tg_ret_graph, edited_information
        )

        if valid_ground:
            return True, tg_ret_graph
        return False, tg_ret_graph

    def _filter_rel_answer_combo_set(self, combo_set, grounded_graphs, query_graphs):
        # if there is in the answers a relation answer which id exceeds the id of some relation
        # of one of the query graphs we must remove it. For example relation answer 0 but one graph
        # has only one node and no relations, so relation answer must be removed.
        min_rel_ans_id = min(len(obj.relations) for obj in query_graphs)

        # remove ans from ground graph
        for g in grounded_graphs:
            g.answers = [
                ans
                for ans in g.answers
                if (not ans.relation_answer)
                or (ans.relation_answer and ans.node_id < min_rel_ans_id)
            ]

        # filter combo_se
        c_set = combo_set
        if combo_set:
            c_set = []
            for c in combo_set:
                if not c[-1]:  # if not relation answer maintain it
                    c_set.append(c)
                    continue
                if c[0] >= min_rel_ans_id:  # filter out, rel does not exist in graph
                    continue
                else:
                    c_set.append(c)

        return c_set, grounded_graphs

    def ground_query(self, query):
        grounded_queries = []
        ungrounded_query = query
        iter = 0
        grounded = False
        while iter < self.max_iterations and not grounded:
            iter += 1
            query = copy.deepcopy(ungrounded_query)
            # TODO do the following with reset_constraints method
            self.graph_grounder.classes_constraints = {"nodes": {}, "answers": {}}
            self.graph_grounder.use_same_answer_set = True
            self.answer_combo_set = None
            self.graph_grounder.allow_property_answers = False
            self.graph_grounder.allow_aggregator_answers = False
            self.graph_grounder.prob_limit_answer = 0
            graphs_grounded = []

            g = min(query.graphs, key=lambda graph: len(graph.nodes))
            self.graph_grounder.classes_constraints["answers"]["possible_node_ids"] = [
                i.id for i in g.nodes
            ]  # possible answers only include nodes that are in the smallest graph

            for graph_index in range(len(query.graphs)):
                grounded, graphs = self.graph_grounder.ground_graph(
                    query.graphs[graph_index]
                )
                if not grounded:
                    break
                if graph_index == 0:
                    constraints = self._create_union_classes_constraints(graphs[0])
                    constraints["answers"]["possible_node_ids"] = (
                        self.graph_grounder.classes_constraints["answers"][
                            "possible_node_ids"
                        ]
                    )
                    self.graph_grounder.classes_constraints = constraints
                    self.graph_grounder.answer_combo_set, graphs = (
                        self._filter_rel_answer_combo_set(
                            self.graph_grounder.answer_combo_set, graphs, query.graphs
                        )
                    )
                random.shuffle(graphs)
                graphs_grounded.append(graphs)

            if not grounded:
                continue
            # graphs_grounded contains the list of different graph groundings, let's pair them up
            max_len = max(len(sublist) for sublist in graphs_grounded)
            graphs = []
            for i in range(max_len):
                row = [sublist[i] for sublist in graphs_grounded if i < len(sublist)]
                if row:
                    graphs.append(row)
            graphs = [i for i in graphs if len(i) == len(query.graphs)]

            for grs in graphs:
                query_tg = copy.deepcopy(query)
                for i in range(len(grs)):
                    query_tg.graphs[i] = grs[i]
                grounded, graph = self._ground_return_graph(query_tg)
                query_tg.return_graph = graph
                # TODO if frounded return graph has x0 as answers but inside queries return x0 and x1 remove x1s from answers
                if grounded:
                    self._remove_redundant_answers_from_subgraphs(query_tg)
                    grounded_queries.append(query_tg)

            if grounded_queries:
                grounded = True

        self.graph_grounder.reset_constraints()
        return grounded, grounded_queries


class ComparisonQueryGrounder:
    def __init__(self, schema_path):
        self.config = None
        if isinstance(schema_path, BaseCypherGraphGrounder):
            self.graph_grounder = schema_path
        else:  # str
            self.graph_grounder = BaseCypherGraphGrounder(schema_path)
        self.max_iterations = max(1, int(self.graph_grounder.max_iterations / 3))

    def set_config_parameters(self, config):
        self.max_iterations = max(1, int(self.graph_grounder.max_iterations / 3))

    def _create_comparable_classes_constraints(self):
        # classes that have a property of DATATYPES_COMPARABLE types
        comp_classes = []
        for i, k in self.graph_grounder.classes.items():
            props = {
                i
                for i in k["properties"]
                if k["properties"][i]["type"] in DATATYPES_COMPARABLE
            }
            if props:
                comp_classes.append(i)
        constraints = {"nodes": {}, "answers": {}}
        # comp_classes = ["Team"] #TODO remember to remove this
        constraints["nodes"][0] = {"name": comp_classes}
        return constraints

    def _create_summable_classes_constraints(self):
        comp_classes = []
        for i, k in self.graph_grounder.classes.items():
            props = {
                i
                for i in k["properties"]
                if k["properties"][i].get("is_summable", False)
            }
            if props:
                comp_classes.append(i)
        constraints = {"nodes": {}, "answers": {}}
        constraints["nodes"][0] = {"name": comp_classes}
        return constraints

    def _get_edited_query(self, query):
        writer = CypherComparisonQueryWriter(
            query,
            classes=self.graph_grounder.classes,
            relations=self.graph_grounder.relations,
        )
        cypher_query = writer.get_graph_query_lines(query)
        i = next(
            (
                i
                for i, line in enumerate(cypher_query)
                if line.startswith("RETURN CASE")
            ),
            len(cypher_query),
        )
        cypher_query = cypher_query[:i]
        cypher_query = [i for i in cypher_query if not i.startswith("WITH")]
        cypher_query = [i for i in cypher_query if not i.startswith("RETURN")]
        line = "RETURN "
        for graph in query.graphs:
            line += f"{graph.variable_name}0, "
        line = line.removesuffix(", ")
        cypher_query.append(line)
        return "\n".join(cypher_query)

    def _set_comparison_properties(self, result, query):
        possible_datatypes = DATATYPES_COMPARABLE
        comp_props = []
        datatype = None
        for graph in query.graphs:
            available_class_properties = {}
            for i, j in self.graph_grounder.classes[graph.nodes[0].name][
                "properties"
            ].items():
                if j["type"] in possible_datatypes:
                    available_class_properties[i] = j
            res = result[f"{graph.variable_name}0"]
            res = [k for k in res.keys() if k in available_class_properties]
            if not res:
                return False
            prop = random.choice(res)
            comp_props.append(prop)
            datatype = available_class_properties[prop]["type"]
            possible_datatypes = [datatype]

        query.comparison_properties = comp_props
        query.comparsion_datatype = datatype
        if query.return_operation:
            if datatype not in ("FLOAT", "INTEGER") and query.comparison_operator in (
                "+",
                "-",
            ):
                query.comparison_operator = random.choice(("<", ">", "="))
        return True

    def ground_query(self, query):
        grounded_queries = []
        ungrounded_query = query
        iter = 0
        grounded = False
        while iter < self.max_iterations and not grounded:
            iter += 1
            query = copy.deepcopy(ungrounded_query)
            self.graph_grounder.classes_constraints = (
                self._create_comparable_classes_constraints()
            )
            if (
                query.return_operation
                and self.graph_grounder.use_schema_field_is_summable
                and query.comparison_operator in ("+", "-")
            ):
                self.graph_grounder.classes_constraints = (
                    self._create_summable_classes_constraints()
                )
            self.graph_grounder.possible_answer_nodes = [0]
            self.graph_grounder.max_answers_num = 1
            self.graph_grounder.prob_limit_answer = 0
            graphs_grounded = []

            for graph_index in range(len(query.graphs)):
                grounded, graphs = self.graph_grounder.ground_graph(
                    query.graphs[graph_index]
                )
                if not grounded:
                    break
                random.shuffle(graphs)
                graphs_grounded.append(graphs)

            if not grounded:
                continue

            # graphs_grounded contains the list of different graph groundings, let's pair them up
            max_len = max(len(sublist) for sublist in graphs_grounded)
            graphs = []
            for i in range(max_len):
                row = [sublist[i] for sublist in graphs_grounded if i < len(sublist)]
                if row:
                    graphs.append(row)
            graphs = [i for i in graphs if len(i) == len(query.graphs)]

            for grs in graphs:
                query_tg = copy.deepcopy(query)
                query_tg.graphs = grs
                cypher_query = self._get_edited_query(query_tg)

                try:
                    cypher_query = self.graph_grounder._get_query_with_limit_offset(
                        cypher_query, query_tg.graphs[0].variable_name
                    )
                    results = self.graph_grounder._execute_query(cypher_query)
                except Exception as e:
                    # TODO remove this print exception
                    print(e)
                    results = []

                if not results:
                    grounded = False
                    continue
                res = random.choice(results)

                grounded = self._set_comparison_properties(res, query_tg)

                if grounded:
                    grounded_queries.append(query_tg)

            if grounded_queries:
                grounded = True

        self.graph_grounder.reset_constraints()
        return grounded, grounded_queries


class CallSubQueryGrounder:
    def __init__(self, schema_path):
        self.config = None
        if isinstance(schema_path, BaseCypherGraphGrounder):
            self.graph_grounder = schema_path
        else:  # str
            self.graph_grounder = BaseCypherGraphGrounder(schema_path)
        self.max_iterations = (
            self.graph_grounder.max_iterations
        )  # TODO probably needs to be adjusted

    def set_config_parameters(self, config):
        self.max_iterations = self.graph_grounder.max_iterations

    def _get_node_classes_constraints(self, query):
        constraints = {"nodes": {}, "answers": {}}
        for i in query.passed_nodes_ids:
            node_class = query.graph.nodes[i].name
            constraints["nodes"][i] = {"name": [node_class]}
        return constraints

    def ground_query(self, query):
        grounded_queries = []
        ungrounded_query = query
        iter = 0
        grounded = False
        while iter < self.max_iterations and not grounded:
            iter += 1
            query = copy.deepcopy(ungrounded_query)
            self.graph_grounder.classes_constraints = {"nodes": {}, "answers": {}}
            self.graph_grounder.force_answer_on_root = True
            self.graph_grounder.prob_limit_answer = 0

            grounded, graphs_out = self.graph_grounder.ground_graph(query.graph)
            if not grounded:
                continue
            random.shuffle(graphs_out)
            query.graph = graphs_out[0]

            self.graph_grounder.classes_constraints = (
                self._get_node_classes_constraints(query)
            )

            possible_answer_nodes_ids = [n.id for n in query.sub_graph.nodes]
            possible_answer_nodes_ids = [
                i for i in possible_answer_nodes_ids if i not in query.passed_nodes_ids
            ]
            self.graph_grounder.classes_constraints["answers"][
                "possible_node_ids"
            ] = possible_answer_nodes_ids
            self.graph_grounder.force_answer_on_root = False
            if not possible_answer_nodes_ids:
                continue

            grounded, graphs_in = self.graph_grounder.ground_graph(query.sub_graph)
            if not grounded:
                continue
            # remove from subgraphs properties that specifies nodes that are passed to the query from outside
            for g_in in graphs_in:
                for node in g_in.nodes:
                    if node.id in query.passed_nodes_ids:
                        node.properties = []
            random.shuffle(graphs_in)

            for i, j in zip(graphs_out, graphs_in):
                query_g = copy.deepcopy(query)
                query_g.graph = i
                query_g.sub_graph = j
                grounded_queries.append(query_g)

            if grounded_queries:
                grounded = True

        self.graph_grounder.reset_constraints()
        return grounded, grounded_queries


class YesNoQueryGrounder:
    # TODO instantiated queries are always true
    def __init__(self, schema_path):
        self.config = None
        if isinstance(schema_path, BaseCypherGraphGrounder):
            self.graph_grounder = schema_path
        else:  # str
            self.graph_grounder = BaseCypherGraphGrounder(schema_path)
        self.yesno_query_has_condition_prob = 0.5

    def set_config_parameters(self, config):
        self.yesno_query_has_condition_prob = config.yesno_query_has_condition_prob

    def _filter_properties_by_identifier_keep_only(self, properties):
        properties = {
            k: v for k, v in properties.items() if v.get("is_identifier", False)
        }
        return properties

    def ground_query(self, query):
        # ground graph
        self.graph_grounder.prob_limit_answer = 0
        grounded, graphs = self.graph_grounder.ground_graph(query.graph)
        queries = []
        if grounded:
            for i in graphs:
                q = SingleQuery()
                q.graph = i
                queries.append(q)
        self.graph_grounder.reset_constraints()
        if not grounded:
            return grounded, queries
        # remove all answers from graphs
        for q in queries:
            q.graph.answers = []

        yesno_queries = []
        for query in queries:
            # run query and return x0
            query_writer = CypherSingleQueryWriter(
                query,
                classes=self.graph_grounder.classes,
                relations=self.graph_grounder.relations,
            )
            cypher_query = query_writer.write_query()
            cypher_query = cypher_query.replace(
                "RETURN", f"RETURN {query.graph.variable_name}0"
            )
            try:
                cypher_query = self.graph_grounder._get_query_with_limit_offset(
                    cypher_query, query.graph.variable_name
                )
                results = self.graph_grounder._execute_query(cypher_query)
            except Exception as e:
                # TODO remove this print exception
                print(e)
                results = []
            if not results:
                continue
            res = random.choice(results)
            # Instantiate an is_identifier param for x0. If not discard.
            # others x0 that are already instantiated might be instantiated with not is_identifier params
            if not query.graph.nodes[0].properties:
                prop_candidates = self.graph_grounder.classes[
                    query.graph.nodes[0].name
                ]["properties"]
                prop_candidates = self._filter_properties_by_identifier_keep_only(
                    prop_candidates
                )
                if prop_candidates:
                    prop, value, datatype, comp, comp_datatype, constraint = (
                        self.graph_grounder._pick_property_and_value(
                            0, res, query.graph, prop_candidates
                        )
                    )
                    if datatype:
                        query.graph.set_property(
                            0,
                            prop,
                            datatype=datatype,
                            value=value,
                            constraint=constraint,
                            component=comp,
                            component_datatype=comp_datatype,
                        )
            if not query.graph.nodes[0].properties:
                continue  # x0 prop instantiation failed

            # either end here or instantiate condition param for yesno query
            yn_query = YesNoQuery()
            yn_query.graph = query.graph

            if random.random() < self.yesno_query_has_condition_prob:
                prop_candidates = self.graph_grounder.classes[
                    query.graph.nodes[0].name
                ]["properties"]
                for p in query.graph.nodes[0].properties:  # remove instantiated props
                    if p in prop_candidates:
                        prop_candidates.pop(p.name)
                # only allow comparables
                prop_candidates = self.graph_grounder._filter_properties_by_datatype(
                    prop_candidates, DATATYPES_COMPARABLE
                )
                if prop_candidates:
                    prop, value, datatype, comp, comp_datatype, constraint = (
                        self.graph_grounder._pick_property_and_value(
                            0, res, query.graph, prop_candidates
                        )
                    )
                    if datatype:
                        yn_query.condition_prop = Property(0)
                        yn_query.condition_prop.name = prop
                        yn_query.condition_prop.datatype = datatype
                        yn_query.condition_prop.value = value
                        yn_query.condition_prop.constraint = constraint
                        yn_query.condition_prop.component = comp
                        yn_query.condition_prop.component_datatype = comp_datatype

            yesno_queries.append(yn_query)

        grounded = len(yesno_queries) > 0
        return grounded, yesno_queries


class MasterGrounder:
    def __init__(self, schema_path, uri=None, user=None, password=None):
        self.config = None
        self.graph_grounder = BaseCypherGraphGrounder(
            schema_path, uri=uri, user=user, password=password
        )

        self.single_grounder = SingleQueryGrounder(self.graph_grounder)
        self.comparison_grounder = ComparisonQueryGrounder(self.graph_grounder)
        self.union_grounder = UnionQueryGrounder(self.graph_grounder)
        self.callsub_grounder = CallSubQueryGrounder(self.graph_grounder)
        self.yesno_grounder = YesNoQueryGrounder(self.graph_grounder)

    def ground_query(self, query):
        self.graph_grounder.reset_constraints(config=self.config)
        if isinstance(query, SingleQuery):
            return self.single_grounder.ground_query(query)
        elif isinstance(query, ComparisonQuery):
            return self.comparison_grounder.ground_query(query)
        elif isinstance(query, UnionQuery):
            return self.union_grounder.ground_query(query)
        elif isinstance(query, CallSubQuery):
            return self.callsub_grounder.ground_query(query)
        elif isinstance(query, YesNoQuery):
            return self.yesno_grounder.ground_query(query)
        else:
            raise ValueError(f"Unknown query type passed to MasterGrounder")

    def set_config(self, config):
        self.config = config
        self.single_grounder.config = config
        self.comparison_grounder.config = config
        self.union_grounder.config = config
        self.callsub_grounder.config = config
        self.yesno_grounder.config = config
        self.graph_grounder.set_config_parameters(config)
        self.union_grounder.set_config_parameters(config)
        self.comparison_grounder.set_config_parameters(config)
        self.callsub_grounder.set_config_parameters(config)
        self.yesno_grounder.set_config_parameters(config)
