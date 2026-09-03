from graph import Graph, Property
from ast import literal_eval


class Query:
    def __init__(self):
        pass


class SingleQuery:
    def __init__(self):
        self.graph = Graph()

    def get_query_type(self):
        for node in self.graph.nodes:
            for agg in node.aggregators:
                if agg.name:
                    if agg.limit_number:
                        return f"single_query_topN_{agg.name}"
                    return f"single_query_{agg.name}"
        return "single_query"

    def to_string(self):
        dic = {"type": "SingleQuery"}
        dic["graph"] = self.graph.to_string()
        return str(dic)

    def ground_anonymously(self, force=False):
        self.graph.ground_anonymously(force=force)

    @classmethod
    def load_from_string(cls, query_string):
        dic = literal_eval(query_string)
        q = SingleQuery()
        q.graph = Graph.load_from_string(dic["graph"])
        return q


class UnionQuery:
    # one answer for node_id, (node_ids of different match should share same return property!?)
    def __init__(self):
        self.graphs = [Graph(), Graph()]
        self.return_graph = Graph()

    def get_query_type(self):
        return "union_query"

    def to_string(self):
        dic = {"type": "UnionQuery"}
        dic["graphs"] = [i.to_string() for i in self.graphs]
        dic["return_graph"] = self.return_graph.to_string()
        return str(dic)

    def ground_anonymously(self, force=False):
        self.return_graph.ground_anonymously(force=force)
        for g in self.graphs:
            g.ground_anonymously(force=force)

    @classmethod
    def load_from_string(cls, query_string):
        dic = literal_eval(query_string)
        q = UnionQuery()
        q.graphs = [Graph.load_from_string(i) for i in dic["graphs"]]
        q.return_graph = Graph.load_from_string(dic["return_graph"])
        return q


class ComparisonQuery:
    # The return is node 0 and just the node or just one property
    def __init__(self):
        self.graphs = [Graph(), Graph()]
        self.comparison_properties = []
        self.comparison_operator = None
        self.comparison_datatype = None
        self.return_operation = False

    def get_query_type(self):
        if self.return_operation:
            return "comparison_query_operation"
        return "comparison_query"

    def to_string(self):
        dic = {"type": "ComparisonQuery"}
        dic["graphs"] = [i.to_string() for i in self.graphs]
        dic["comparison_properties"] = self.comparison_properties
        dic["comparison_operator"] = self.comparison_operator
        dic["comparison_datatype"] = self.comparison_datatype
        dic["return_operation"] = self.return_operation
        return str(dic)

    def ground_anonymously(self, force=False):
        for g in self.graphs:
            g.ground_anonymously(force=force)
        self.comparison_properties = ["B" for _ in self.comparison_properties]

    @classmethod
    def load_from_string(cls, query_string):
        dic = literal_eval(query_string)
        q = ComparisonQuery()
        q.graphs = [Graph.load_from_string(i) for i in dic["graphs"]]
        q.comparison_properties = dic["comparison_properties"]
        q.comparison_operator = dic["comparison_operator"]
        q.comparison_datatype = dic["comparison_datatype"]
        q.return_operation = dic["return_operation"]
        return q


class CallSubQuery:
    def __init__(self):
        self.graph = Graph()
        self.sub_graph = Graph()
        self.passed_nodes_ids = []
        self.subquery_ret_variable_name = "sb"

    def get_query_type(self):
        return "subcall_query"

    def to_string(self):
        dic = {"type": "CallSubQuery"}
        dic["graph"] = self.graph.to_string()
        dic["sub_graph"] = self.sub_graph.to_string()
        dic["passed_nodes_ids"] = self.passed_nodes_ids
        dic["subquery_ret_variable_name"] = self.subquery_ret_variable_name
        return str(dic)

    def ground_anonymously(self, force=False):
        self.graph.ground_anonymously(force=force)
        self.sub_graph.ground_anonymously(force=force)

    @classmethod
    def load_from_string(cls, query_string):
        dic = literal_eval(query_string)
        q = CallSubQuery()
        q.graph = Graph.load_from_string(dic["graph"])
        q.sub_graph = Graph.load_from_string(dic["sub_graph"])
        q.passed_nodes_ids = dic["passed_nodes_ids"]
        q.subquery_ret_variable_name = dic["subquery_ret_variable_name"]
        return q


class YesNoQuery:
    def __init__(self):
        self.graph = Graph()
        self.condition_prop = None

    def get_query_type(self):
        if self.condition_prop:
            return "yesno_query_condition"
        return "yesno_query_existence"

    def to_string(self):
        dic = {"type": "YesNoQuery"}
        dic["graph"] = self.graph.to_string()
        dic["condition_prop"] = (
            self.condition_prop.to_string() if self.condition_prop else None
        )
        return str(dic)

    def ground_anonymously(self, force=False):
        self.graph.ground_anonymously(force=force)
        # TODO anonymize condition prop

    @classmethod
    def load_from_string(cls, query_string):
        dic = literal_eval(query_string)
        q = YesNoQuery()
        q.graph = Graph.load_from_string(dic["graph"])
        q.condition_prop = (
            Property.load_from_string(dic["condition_prop"])
            if dic["condition_prop"]
            else None
        )
        return q


def load_query_from_string(graph_string, query_type):
    if query_type.startswith("single_query"):
        query = SingleQuery.load_from_string(graph_string)
    elif query_type.startswith("union_query"):
        query = UnionQuery.load_from_string(graph_string)
    elif query_type.startswith("comparison_query"):
        query = ComparisonQuery.load_from_string(graph_string)
    elif query_type.startswith("subcall_query"):
        query = CallSubQuery.load_from_string(graph_string)
    elif query_type.startswith("yesno_query"):
        query = YesNoQuery.load_from_string(graph_string)
    else:
        raise ValueError(f"attempt to load an unknown query type: {query_type}")
    return query
