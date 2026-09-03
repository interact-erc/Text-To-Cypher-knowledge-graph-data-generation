from ast import literal_eval
from neo4j.time import Duration
import isodate
from datetime import timedelta


def iso_to_neo4j_duration(iso_str: str) -> Duration:
    parsed = isodate.parse_duration(iso_str)

    years = months = days = seconds = nanoseconds = 0

    # Case 1: timedelta (no months/years)
    if isinstance(parsed, timedelta):
        days = parsed.days
        seconds = parsed.seconds
        nanoseconds = parsed.microseconds * 1000

    # Case 2: isodate.duration.Duration
    else:
        years = getattr(parsed, "years", 0) or 0
        months = getattr(parsed, "months", 0) or 0
        days = getattr(parsed, "days", 0) or 0

        # seconds may include fractional part
        total_seconds = getattr(parsed, "seconds", 0) or 0

        # split seconds + fractional part
        seconds = int(total_seconds)
        fractional = total_seconds - seconds

        nanoseconds = int(round(fractional * 1_000_000_000))

        # also include microseconds if present
        micro = getattr(parsed, "microseconds", 0) or 0
        nanoseconds += micro * 1000

    return Duration(
        years=years,
        months=months,
        days=days,
        seconds=seconds,
        nanoseconds=nanoseconds,
    )


class Property:
    def __init__(self, id):
        self.id = id
        self.name = None
        self.datatype = None
        self.value = None
        self.constraint = "="
        self.component = None
        self.component_datatype = None
        self.negation = False
        self.is_null = False
        self.or_disjunction = False

    def to_string(self):
        value = self.value
        if self.datatype == "DURATION":
            value = str(value)
        dic = {
            "id": self.id,
            "name": self.name,
            "datatype": self.datatype,
            "value": self.value,
            "constraint": self.constraint,
            "component": self.component,
            "component_datatype": self.component_datatype,
            "negation": self.negation,
            "is_null": self.is_null,
            "or_disjunction": self.or_disjunction,
        }
        return str(dic)

    @classmethod
    def load_from_string(cls, obj_string):
        dic = literal_eval(obj_string)
        prop = Property(dic["id"])
        prop.name = dic["name"]
        prop.datatype = dic["datatype"]
        prop.value = dic["value"]
        prop.constraint = dic["constraint"]
        prop.component = dic["component"]
        prop.component_datatype = dic["component_datatype"]
        prop.negation = dic["negation"]
        prop.is_null = dic["is_null"]
        prop.or_disjunction = dic["or_disjunction"]
        if prop.datatype == "DURATION" and not prop.component and prop.value:
            prop.value = iso_to_neo4j_duration(prop.value)
        return prop


class Aggregator:
    def __init__(self):
        self.name = None
        self.property = None
        self.limit_number = None
        self.outer_aggregator_name = None
        self.is_returned_answer = False
        self.relation_aggr = False

    def to_string(self):
        dic = {
            "name": self.name,
            "property": self.property.to_string(),
            "limit_number": self.limit_number,
            "outer_aggregator_name": self.outer_aggregator_name,
            "is_returned_answer": self.is_returned_answer,
            "relation_aggr": self.relation_aggr,
        }
        return str(dic)

    @classmethod
    def load_from_string(cls, obj_string):
        dic = literal_eval(obj_string)
        agg = Aggregator()
        agg.name = dic["name"]
        agg.property = Property.load_from_string(dic["property"])
        agg.limit_number = dic["limit_number"]
        agg.outer_aggregator_name = dic["outer_aggregator_name"]
        agg.is_returned_answer = dic["is_returned_answer"]
        agg.relation_aggr = dic["relation_aggr"]
        return agg


class Node:
    def __init__(self, id):
        self.id = id
        self.name = None
        self.relations = []
        self.properties = []
        self.aggregators = []

        self.is_edge_node = True
        self.is_root_node = False

    def to_string(self):
        dic = {
            "id": self.id,
            "name": self.name,
            "relations": [r.id for r in self.relations],
            "properties": [i.to_string() for i in self.properties],
            "aggregators": [i.to_string() for i in self.aggregators],
            "is_edge_node": self.is_edge_node,
            "is_root_node": self.is_root_node,
        }
        return str(dic)

    @classmethod
    def load_from_string(cls, obj_string):
        dic = literal_eval(obj_string)
        node = Node(dic["id"])
        node.name = dic["name"]
        node.relations = dic["relations"]
        node.properties = [Property.load_from_string(i) for i in dic["properties"]]
        node.aggregators = [Aggregator.load_from_string(i) for i in dic["aggregators"]]
        node.is_edge_node = dic["is_edge_node"]
        node.is_root_node = dic["is_root_node"]
        return node


class Relation:
    def __init__(self, id, in_node, out_node):
        self.id = id
        self.name = None
        self.in_node = in_node  # starting node
        self.out_node = out_node  # destination node
        self.properties = []
        self.aggregators = []
        self.optional_match = False
        self.multi_rel = False
        self.multi_rel_names = []
        self.hop_min = None
        self.hop_max = None

    def to_string(self):
        dic = {
            "id": self.id,
            "name": self.name,
            "in_node": self.in_node.id,
            "out_node": self.out_node.id,
            "properties": [i.to_string() for i in self.properties],
            "aggregators": [i.to_string() for i in self.aggregators],
            "optional_match": self.optional_match,
            "multi_rel": self.multi_rel,
            "multi_rel_names": self.multi_rel_names,
            "hop_min": self.hop_min,
            "hop_max": self.hop_max,
        }
        return str(dic)

    @classmethod
    def load_from_string(cls, obj_string):
        dic = literal_eval(obj_string)
        rel = Relation(dic["id"], dic["in_node"], dic["out_node"])
        rel.name = dic["name"]
        rel.properties = [Property.load_from_string(i) for i in dic["properties"]]
        rel.aggregators = [Aggregator.load_from_string(i) for i in dic["aggregators"]]
        rel.optional_match = dic["optional_match"]
        rel.multi_rel = dic["multi_rel"]
        rel.multi_rel_names = dic["multi_rel_names"]
        rel.hop_min = dic["hop_min"]
        rel.hop_max = dic["hop_max"]
        return rel


class Answer:
    def __init__(self, id):
        self.node_id = id
        self.name = None
        self.aggregator_name = None
        self.outer_aggregator_name = None
        self.outer_aggregator_target_node_id = None
        self.relation_answer = False
        self.component = None
        self.group_by = False

    def to_string(self):
        dic = {
            "node_id": self.node_id,
            "name": self.name,
            "aggregator_name": self.aggregator_name,
            "outer_aggregator_name": self.outer_aggregator_name,
            "outer_aggregator_target_node_id": self.outer_aggregator_target_node_id,
            "relation_answer": self.relation_answer,
            "component": self.component,
            "group_by": self.group_by,
        }
        return str(dic)

    @classmethod
    def load_from_string(cls, obj_string):
        dic = literal_eval(obj_string)
        ans = Answer(dic["node_id"])
        ans.name = dic["name"]
        ans.aggregator_name = dic["aggregator_name"]
        ans.outer_aggregator_name = dic["outer_aggregator_name"]
        ans.outer_aggregator_target_node_id = dic["outer_aggregator_target_node_id"]
        ans.relation_answer = dic["relation_answer"]
        ans.component = dic["component"]
        ans.group_by = dic["group_by"]
        return ans


class Graph:
    def __init__(self):
        node = Node(0)
        node.is_edge_node = False
        node.is_root_node = True
        self.root_node = node

        self.nodes = [node]
        self.relations = []
        answer = Answer(0)
        self.answers = [answer]
        self.limit_return = None
        self.loop_relation = None

        self.variable_name = "x"
        self.relation_variable_name = "r"
        self.aggregator_variable_name = "z"
        self.aggregator_relation_variable_name = "zr"

    def add_relation(
        self,
        node_id,
        out_relation=True,
        rel_name=None,
        optional_match=False,
        multi_rel=False,
        multi_rel_names=[],
    ):
        # if out_relation -> relation is from node_id to new_node, else from new_node to node_id
        existing_node = next(node for node in self.nodes if node.id == node_id)
        new_node = Node(len(self.nodes))
        rel_id = len(self.relations)
        if out_relation:
            relation = Relation(rel_id, existing_node, new_node)
        else:
            relation = Relation(rel_id, new_node, existing_node)
        relation.name = rel_name
        relation.optional_match = optional_match
        relation.multi_rel = multi_rel
        relation.multi_rel_names = multi_rel_names
        self.nodes.append(new_node)
        self.relations.append(relation)
        new_node.relations.append(relation)
        existing_node.relations.append(relation)
        existing_node.is_edge_node = False
        return new_node.id

    def set_property(
        self,
        node_id,
        property_name,
        datatype="STRING",
        value=None,
        constraint="=",
        component=None,
        component_datatype=None,
        negation=False,
        is_null=False,
        or_disjunction=False,
    ):
        node = next(node for node in self.nodes if node.id == node_id)
        property = Property(len(node.properties))
        property.name = property_name
        property.datatype = datatype
        property.value = value
        property.constraint = constraint
        property.component = component
        property.component_datatype = component_datatype
        property.negation = negation
        property.is_null = is_null
        property.or_disjunction = or_disjunction
        node.properties.append(property)
        return property.id

    def set_property_value(self, node_id, property_id, value):
        node = next(node for node in self.nodes if node.id == node_id)
        property = next(
            property for property in node.properties if property.id == property_id
        )
        property.value = value

    def set_relation_property(
        self,
        relation_id,
        property_name,
        datatype="STRING",
        value=None,
        constraint="=",
        component=None,
        component_datatype=None,
        negation=False,
        is_null=False,
        or_disjunction=False,
    ):
        # TODO ADD CONSTRAINT OPTION
        relation = next(
            relation for relation in self.relations if relation.id == relation_id
        )
        property = Property(len(relation.properties))
        property.name = property_name
        property.datatype = datatype
        property.value = value
        property.constraint = constraint
        property.component = component
        property.component_datatype = component_datatype
        property.negation = negation
        property.is_null = is_null
        property.or_disjunction = or_disjunction
        relation.properties.append(property)
        return property.id

    def set_relation_property_value(self, relation_id, property_id, value):
        relation = next(
            relation for relation in self.relations if relation.id == relation_id
        )
        property = next(
            property for property in relation.properties if property.id == property_id
        )
        property.value = value

    def set_answer(
        self,
        node_id,
        property_name=None,
        aggregator_name=None,
        outer_aggregator_name=None,
        relation_answer=False,
        component=None,
    ):
        answer = Answer(node_id)
        answer.name = property_name
        answer.aggregator_name = aggregator_name
        answer.outer_aggregator_name = outer_aggregator_name
        answer.relation_answer = relation_answer
        answer.component = component
        self.answers.append(answer)

    def set_aggregator(
        self,
        node_id,
        aggregator_name,
        constraint=None,
        property_name=None,
        value=None,
        datatype=None,
        outer_aggregator_name=None,
        is_returned_answer=False,
    ):
        node = next(node for node in self.nodes if node.id == node_id)
        aggregator = Aggregator()
        aggregator.name = aggregator_name
        property = Property(len(node.aggregators))
        property.name = property_name
        property.constraint = constraint
        property.value = value
        property.datatype = datatype
        aggregator.property = property
        aggregator.outer_aggregator_name = outer_aggregator_name
        aggregator.is_returned_answer = is_returned_answer

        node.aggregators.append(aggregator)

    def set_relation_aggregator(
        self,
        relation_id,
        aggregator_name,
        constraint=None,
        property_name=None,
        value=None,
        datatype=None,
        outer_aggregator_name=None,
        is_returned_answer=False,
    ):
        relation = next(rel for rel in self.relations if rel.id == relation_id)
        aggregator = Aggregator()
        aggregator.name = aggregator_name
        property = Property(len(relation.aggregators))
        property.name = property_name
        property.constraint = constraint
        property.value = value
        property.datatype = datatype
        aggregator.property = property
        aggregator.outer_aggregator_name = outer_aggregator_name
        aggregator.is_returned_answer = is_returned_answer
        aggregator.relation_aggr = True

        relation.aggregators.append(aggregator)

    def set_return_limit(self, limit):
        self.limit_return = limit

    def _recursively_mark_rerooted_nodes(
        self, relation, next_node_id, from_node, correspondences
    ):
        to_node = relation.in_node
        if to_node == from_node:
            to_node = relation.out_node

        correspondences[to_node.id] = next_node_id
        to_node.id = next_node_id
        next_node_id += 1

        for rel in to_node.relations:
            if rel != relation:
                next_node_id, correspondences = self._recursively_mark_rerooted_nodes(
                    rel, next_node_id, to_node, correspondences
                )

        return next_node_id, correspondences

    def reroot_graph(self, root_id):
        self.root_node.is_edge_node = len(self.root_node.relations) == 1
        self.root_node.is_root_node = False
        root_node = self.nodes[root_id]
        root_node.is_edge_node = False
        root_node.is_root_node = True
        self.root_node = root_node

        correspondences = {n.id: n.id for n in self.nodes}  # old_node_id -> new_node_id
        correspondences[root_id] = 0
        self.root_node.id = 0

        next_node_id = 1
        for relation in self.root_node.relations:
            next_node_id, correspondences = self._recursively_mark_rerooted_nodes(
                relation, next_node_id, self.root_node, correspondences
            )

        for answer in self.answers:
            answer.node_id = correspondences[answer.node_id]

        return correspondences

    def ground_anonymously(self, force=False):
        for relation in self.relations:
            if not relation.name or force:
                relation.name = f"R{relation.id}"
            for property in relation.properties:
                if not property.name or force:
                    property.name = f"RP{relation.id}{property.id}"
                if not property.datatype:
                    property.datatype = "STRING"
                if not property.value or force:
                    property.value = f"RE{relation.id}{property.id}"
                if property.component and force:
                    property.component = None
            for aggregator in relation.aggregators:
                property = aggregator.property
                if not property.name or force:
                    property.name = f"AR{relation.id}{property.id}"
                if not property.datatype:
                    property.datatype = "STRING"
                if not property.value or force:
                    property.value = f"AR{relation.id}{property.id}"
                if property.component and force:
                    property.component = None

        for node in self.nodes:
            if not node.name or force:
                node.name = f"N{node.id}"
            for property in node.properties:
                if not property.name or force:
                    property.name = f"P{node.id}{property.id}"
                if not property.datatype:
                    property.datatype = "STRING"
                if not property.value or force:
                    property.value = f"E{node.id}{property.id}"
                if property.component and force:
                    property.component = None
            for aggregator in node.aggregators:
                property = aggregator.property
                if not property.name or force:
                    property.name = f"A{node.id}{property.id}"
                if not property.datatype:
                    property.datatype = "STRING"
                if not property.value or force:
                    property.value = f"A{node.id}{property.id}"
                if property.component and force:
                    property.component = None
        for answer in self.answers:
            if answer.name:
                answer.name = f"B{answer.node_id}"
            if answer.component and force:
                answer.component = None

    def to_string(self):
        dic = {}
        dic["root_node_id"] = self.root_node.id
        dic["nodes"] = [n.to_string() for n in self.nodes]
        dic["relations"] = [r.to_string() for r in self.relations]
        dic["answers"] = [a.to_string() for a in self.answers]
        dic["limit_return"] = self.limit_return
        dic["loop_relation"] = (
            None if not self.loop_relation else self.loop_relation.to_string()
        )
        dic["variable_name"] = self.variable_name
        dic["relation_variable_name"] = self.relation_variable_name
        dic["aggregator_variable_name"] = self.aggregator_variable_name
        return str(dic)

    @classmethod
    def load_from_string(cls, graph_string):
        dic = literal_eval(graph_string)
        graph = Graph()
        graph.nodes = [Node.load_from_string(i) for i in dic["nodes"]]
        graph.relations = [Relation.load_from_string(i) for i in dic["relations"]]
        graph.answers = [Answer.load_from_string(i) for i in dic["answers"]]
        graph.limit_return = dic["limit_return"]
        graph.loop_relation = (
            None
            if not dic["loop_relation"]
            else Relation.load_from_string(dic["loop_relation"])
        )
        graph.variable_name = dic["variable_name"]
        graph.relation_variable_name = dic["relation_variable_name"]
        graph.aggregator_variable_name = dic["aggregator_variable_name"]

        graph.root_node = graph.nodes[dic["root_node_id"]]
        for node in graph.nodes:
            node.relations = [graph.relations[i] for i in node.relations]
        for relation in graph.relations:
            relation.in_node = graph.nodes[relation.in_node]
            relation.out_node = graph.nodes[relation.out_node]
        if graph.loop_relation:
            graph.loop_relation.in_node = graph.nodes[graph.loop_relation.in_node]
            graph.loop_relation.out_node = graph.nodes[graph.loop_relation.out_node]

        return graph
