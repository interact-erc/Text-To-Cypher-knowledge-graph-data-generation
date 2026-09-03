import itertools
import math
import copy
import random
from graph import Graph, Relation
from query import SingleQuery, ComparisonQuery, UnionQuery, CallSubQuery, YesNoQuery
from utils import VARIABLE_NAMES, get_opposite_relation_node


class PatternGenerator:
    def __init__(self):
        self.NEGATIVE_ZERO = -100

    def matrix_to_string(self, m):
        m = [str(item) for row in m for item in row]
        m = ".".join(m)
        return m

    def _get_isomorphic_matrix_representations(self, matrix):
        numbers = list(range(1, len(matrix)))
        permutations = list(itertools.permutations(numbers))
        permutations = [(0,) + perm for perm in permutations]
        matrixes = set()
        for permutation in permutations:
            m = [[0 for _ in matrix] for _ in matrix]
            for i in range(len(matrix)):
                for j in range(len(matrix)):
                    m[i][j] = matrix[permutation[i]][permutation[j]]
            m = self.matrix_to_string(m)
            matrixes.add(m)

        return matrixes

    def matrix_string_to_matrix(self, m):
        m = list(map(int, m.split(".")))
        n = int(math.sqrt(len(m)))
        m = [m[i : i + n] for i in range(0, len(m), n)]
        return m

    def _enlarge_matrix_by_1(self, m):
        for i in m:
            i.append(0)
        m.append([0 for _ in m[0]])
        return m

    def _update_patterns(self, pattern, patterns, matrix):
        # patterns made of [set(of all isomorphic matrix_string), [list of pattern]]
        # pattern is [encoding, matrix_string]
        enc, matr = pattern
        found_match = False
        for pt in patterns:
            if matr in pt[0]:
                found_match = True
                pt[1].append(pattern)

        if not found_match:
            isomorphic_mat = self._get_isomorphic_matrix_representations(matrix)
            patterns.append([isomorphic_mat, [pattern]])

        return patterns

    def _get_base_patterns(self, max_n):
        # This is computationally feasible only for a small max_n (max_n=9 already takes a bit).
        matr_1 = [[0]]
        matr_1 = self.matrix_to_string(matr_1)
        enc_1 = []
        set_1 = set()
        set_1.add(matr_1)
        patterns_all = {1: [[set_1, [(enc_1, matr_1)]]]}

        for i in range(2, max_n + 1):
            patterns_prev = patterns_all[i - 1]
            patterns_i = []
            for patterns in patterns_prev:
                for patt_enc, patt_matr in patterns[1]:
                    patt_matr = self.matrix_string_to_matrix(patt_matr)
                    enl_matr = self._enlarge_matrix_by_1(patt_matr)
                    # add out rel
                    for j in range(0, len(enl_matr) - 1):
                        m = copy.deepcopy(enl_matr)
                        m[j][-1] = 1
                        ms = self.matrix_to_string(m)
                        e = patt_enc + [j]
                        patterns_i = self._update_patterns([e, ms], patterns_i, m)

                    # add in rel
                    for j in range(0, len(enl_matr) - 1):
                        m = copy.deepcopy(enl_matr)
                        m[-1][j] = -1
                        ms = self.matrix_to_string(m)
                        if j == 0:
                            e = patt_enc + [self.NEGATIVE_ZERO]
                        else:
                            e = patt_enc + [-j]
                        patterns_i = self._update_patterns([e, ms], patterns_i, m)

            patterns_all[i] = patterns_i

        return patterns_all

    def generate_patterns(self, n_max, n_min):
        base_patterns = self._get_base_patterns(n_max)
        # keep encodings only
        base_patterns = [base_patterns[i] for i in base_patterns.keys() if i >= n_min]
        base_patterns = [
            [[tuple(k[0]) for k in j[1]] for j in i] for i in base_patterns
        ]
        return base_patterns

    def pattern_to_graph(self, pattern):
        # encoding is (0,1,-2) number indicates which previous node to add relation. If negative add in_relation
        graph = Graph()
        for i in pattern:
            if i == self.NEGATIVE_ZERO:
                graph.add_relation(0, out_relation=False)
            elif i < 0:
                graph.add_relation(i * -1, out_relation=False)
            else:
                graph.add_relation(i)
        return graph


class QueryPatternsProvider:
    def __init__(self, patterns, pattern_generator):
        self.patterns_by_length = patterns
        self.patterns = [p for i in self.patterns_by_length for p in i]
        self.pattern_generator = pattern_generator

        self.prob_single_query = 0.8
        self.prob_comparison_query = 0.05
        self.prob_union_query = 0.05
        self.prob_callsub_query = 0.05
        self.prob_yesno_query = 0.05
        self.prob_loop_relation = 0.05
        self.prob_hop_relation = 0.02
        self.hop_relation_min_limit = 3
        self.prob_hop_relation_has_max = 0.7
        self.hop_relation_max_limit = 6
        self.hop_relation_max_query_nodes = 3
        self.prob_aggregator = 0.1
        self.prob_aggregator_relation = 0.3
        self.prob_aggregator_sum = 0.2
        self.prob_aggregator_avg = 0.2
        self.prob_aggregator_count = 0.2
        self.prob_aggregator_max = 0.2
        self.prob_aggregator_min = 0.2
        self.prob_count_aggregator_has_property = 0.05
        self.aggregator_node_max_num = 2
        self.prob_aggregator_node_multiple = 0.2
        self.prob_nested_aggregator = 0.2
        self.prob_answer_return_node_aggregator = 0.3
        self.comparison_query_operation_prob = 0.5
        self.comparison_query_max_subgraphs = 2
        self.union_query_max_subgraphs = 2
        self.callsub_query_max_passed_nodes = 2
        self.callsub_query_sub_prob_aggregator_node = 0.9

    def set_params_from_config(self, config):
        self.prob_single_query = config.prob_generating_single_query
        self.prob_comparison_query = config.prob_generating_comparison_query
        self.prob_union_query = config.prob_generating_union_query
        self.prob_callsub_query = config.prob_generating_call_sub_query
        self.prob_yesno_query = config.prob_generating_yesno_query
        self.prob_loop_relation = config.prob_loop_relation
        self.prob_hop_relation = config.prob_hop_relation
        self.hop_relation_min_limit = config.hop_relation_min_limit
        self.prob_hop_relation_has_max = config.prob_hop_relation_has_max
        self.hop_relation_max_limit = config.hop_relation_max_limit
        self.hop_relation_max_query_nodes = config.hop_relation_max_query_nodes
        self.prob_aggregator = config.prob_aggregator_node
        self.prob_aggregator_relation = config.prob_aggregator_relation
        self.prob_aggregator_sum = config.prob_aggregator_sum
        self.prob_aggregator_avg = config.prob_aggregator_avg
        self.prob_aggregator_count = config.prob_aggregator_count
        self.prob_aggregator_max = config.prob_aggregator_max
        self.prob_aggregator_min = config.prob_aggregator_min
        self.prob_count_aggregator_has_property = (
            config.prob_count_aggregator_has_property
        )
        self.aggregator_node_max_num = config.aggregator_node_max_num
        self.prob_aggregator_node_multiple = config.prob_aggregator_node_multiple
        self.prob_nested_aggregator = config.prob_nested_aggregator
        self.prob_answer_return_node_aggregator = (
            config.prob_answer_return_node_aggregator
        )
        self.comparison_query_operation_prob = config.comparison_query_operation_prob
        self.comparison_query_max_subgraphs = config.comparison_query_max_subgraphs
        self.union_query_max_subgraphs = config.union_query_max_subgraphs
        self.callsub_query_max_passed_nodes = config.callsub_query_max_passed_nodes
        self.callsub_query_sub_prob_aggregator_node = (
            config.callsub_query_sub_prob_aggregator_node
        )

    def _add_loop_relation(self, graph):
        in_node = random.choice(graph.nodes)
        r = random.choice(in_node.relations)
        if r.aggregators:
            return
        out_node = get_opposite_relation_node(r, in_node)
        rel = Relation(100, in_node, out_node)
        graph.loop_relation = rel

    def _add_hop_relation(self, graph):
        r_cand = [r for r in graph.relations if not r.aggregators]
        r = random.choice(r_cand)
        r.hop_min = random.choice([2, self.hop_relation_min_limit])
        if random.random() <= self.prob_hop_relation_has_max:
            r.hop_max = random.choice(
                [self.hop_relation_min_limit + 1, self.hop_relation_max_limit]
            )

    def _add_aggregator(
        self, graph, possible_nodes_ids=None, previous_aggrs=[], relation_aggr=False
    ):
        prob_aggr_max = self.prob_aggregator_max
        prob_aggr_min = self.prob_aggregator_min
        if previous_aggrs:
            prob_aggr_max = 0
            prob_aggr_min = 0

        weights_aggr = (
            prob_aggr_max,
            prob_aggr_min,
            self.prob_aggregator_count,
            self.prob_aggregator_sum,
            self.prob_aggregator_avg,
        )
        if not sum(weights_aggr) > 0:
            return None
        aggr = random.choices(
            ("MAX", "MIN", "COUNT", "SUM", "AVG"),
            weights=weights_aggr,
            k=1,
        )[0]
        prop = "ap"
        datatype = "INTEGER"  # TODO check if it's ok
        constraint = None
        if aggr in ("SUM", "AVG"):
            constraint = random.choice(("<", ">", "<=", ">="))
        if aggr == "COUNT":
            prop = None
            if random.random() <= self.prob_count_aggregator_has_property:
                prop = "ap"
            constraint = random.choice(("<", ">", "<=", ">=", "="))
        nodes = graph.nodes
        if relation_aggr:
            nodes = graph.relations
        if possible_nodes_ids:
            nodes = [n for n in nodes if n.id in possible_nodes_ids]

        if previous_aggrs:
            for item in previous_aggrs:
                id_val, aggr_val, rel_aggr_val = (
                    item["id"],
                    item["aggr"],
                    item["rel_aggr"],
                )
                if aggr == aggr_val and rel_aggr_val == relation_aggr:
                    nodes = [n for n in nodes if n.id != id_val]

        if aggr in ("COUNT", "SUM", "AVG") and relation_aggr:
            nodes = [
                i for i in nodes if i.id != 0
            ]  # no count sum avg on returning node

        outer_aggr = None
        if random.random() <= self.prob_nested_aggregator:
            if aggr in ("SUM", "AVG"):
                outer_cands = ["MIN", "MAX"]
            elif aggr in ("COUNT"):
                outer_cands = ["AVG", "SUM", "MIN", "MAX"]
            else:
                outer_cands = []

            if previous_aggrs:
                for item in previous_aggrs:
                    aggr_val, outer_val = item["aggr"], item["outer_aggr"]
                    if aggr_val in ("MIN", "MAX") or outer_val in ("MIN", "MAX"):
                        outer_cands = [
                            i for i in outer_cands if i not in ("MIN", "MAX")
                        ]

            if outer_cands:
                outer_aggr = random.choice(outer_cands)

        is_returned_answer = False
        if constraint != "=":
            is_returned_answer = (
                random.random() <= self.prob_answer_return_node_aggregator
            )
        if nodes:
            node = random.choice(nodes)
            if relation_aggr:
                graph.set_relation_aggregator(
                    node.id,
                    aggr,
                    property_name=prop,
                    constraint=constraint,
                    datatype=datatype,
                    outer_aggregator_name=outer_aggr,
                    is_returned_answer=is_returned_answer,
                )
            else:
                graph.set_aggregator(
                    node.id,
                    aggr,
                    property_name=prop,
                    constraint=constraint,
                    datatype=datatype,
                    outer_aggregator_name=outer_aggr,
                    is_returned_answer=is_returned_answer,
                )
            return {
                "id": node.id,
                "aggr": aggr,
                "outer_aggr": outer_aggr,
                "rel_aggr": relation_aggr,
            }

    def _get_next_single_query(self):
        pattern = random.choice(random.choice(self.patterns))
        graph = self.pattern_generator.pattern_to_graph(pattern)

        if random.random() <= self.prob_aggregator:
            agrs = []
            ag = self._add_aggregator(
                graph, relation_aggr=random.random() < self.prob_aggregator_relation
            )
            if ag:
                agrs.append(ag)
                if self.aggregator_node_max_num > 1 and ag["aggr"] not in (
                    "MAX",
                    "MIN",
                ):
                    if random.random() <= self.prob_aggregator_node_multiple:
                        for _ in range(
                            random.randint(1, self.aggregator_node_max_num - 1)
                        ):
                            ag = self._add_aggregator(
                                graph,
                                previous_aggrs=agrs,
                                relation_aggr=random.random()
                                < self.prob_aggregator_relation,
                            )
                            if ag:
                                agrs.append(ag)

        if len(graph.nodes) >= 2 and random.random() <= self.prob_loop_relation:
            self._add_loop_relation(graph)
        elif (
            len(graph.nodes) >= 2
            and len(graph.nodes) <= self.hop_relation_max_query_nodes
            and random.random() <= self.prob_hop_relation
        ):
            self._add_hop_relation(graph)

        query = SingleQuery()
        query.graph = graph
        return query

    def _get_next_comparison_query(self):
        graphs = []
        operator_comparison = random.random() < self.comparison_query_operation_prob
        max_subgraphs = (
            self.comparison_query_max_subgraphs if not operator_comparison else 2
        )
        for i in range(random.randint(2, max_subgraphs)):
            pattern = random.choice(random.choice(self.patterns))
            graph = self.pattern_generator.pattern_to_graph(pattern)
            graph.variable_name = VARIABLE_NAMES[i]
            graphs.append(graph)
        query = ComparisonQuery()
        query.graphs = graphs
        if operator_comparison:
            query.return_operation = True
            query.comparison_operator = random.choice(("<", ">", "+", "-", "="))
        else:
            query.comparison_operator = random.choice(
                ("<", ">")
            )  # TODO "<=", ">=" are not supported yet from comparison query (writer)
        query.comparison_properties = [f"c{i}" for i in range(len(graphs))]
        return query

    def _get_next_union_query(self):
        graphs = []
        for _ in range(random.randint(2, self.union_query_max_subgraphs)):
            pattern = random.choice(random.choice(self.patterns))
            graph = self.pattern_generator.pattern_to_graph(pattern)
            graphs.append(graph)
        query = UnionQuery()
        query.graphs = graphs
        return query

    def _get_next_callsub_query(self):
        pattern_1 = random.choice(random.choice(self.patterns))
        graph_1 = self.pattern_generator.pattern_to_graph(pattern_1)
        pattern_2 = random.choice(random.choice(self.patterns))
        if len(self.patterns) == 1:
            raise ValueError("Subcall query requires max_nodes_per_graph >= 2")
        if len(self.patterns[0]) == 0:  # avoid taking pattern with only one node
            pattern_2 = random.choice(random.choice(self.patterns[1:]))
        graph_2 = self.pattern_generator.pattern_to_graph(pattern_2)
        query = CallSubQuery()
        query.graph = graph_1
        query.sub_graph = graph_2
        num_passed_nodes = random.randint(1, self.callsub_query_max_passed_nodes)
        if len(graph_1.nodes) <= len(graph_2.nodes):
            num_passed_nodes = (
                min(num_passed_nodes, len(graph_1.nodes)) - 1 - 1
            )  # one for the zero, one to leave one available for answer
            nodes = [n.id for n in graph_1.nodes if n.id != 0]
        else:
            num_passed_nodes = min(num_passed_nodes, len(graph_2.nodes)) - 1 - 1
            nodes = [n.id for n in graph_2.nodes if n.id != 0]
        query.passed_nodes_ids = [0]
        if nodes:
            query.passed_nodes_ids += random.choices(nodes, k=num_passed_nodes)

        if random.random() <= self.callsub_query_sub_prob_aggregator_node:
            possible_nodes = [i.id for i in query.sub_graph.nodes]
            possible_nodes = [
                i for i in possible_nodes if i not in query.passed_nodes_ids
            ]
            self._add_aggregator(
                query.sub_graph, possible_nodes_ids=possible_nodes, relation_aggr=False
            )
        return query

    def _get_next_yesno_query(self):
        pattern = random.choice(random.choice(self.patterns))
        graph = self.pattern_generator.pattern_to_graph(pattern)
        # if random.random() <= self.prob_aggregator:
        #    self._add_aggregator(graph)
        query = YesNoQuery()
        query.graph = graph
        return query

    def get_next_query(self):
        queries = (
            self._get_next_single_query,
            self._get_next_comparison_query,
            self._get_next_union_query,
            self._get_next_callsub_query,
            self._get_next_yesno_query,
        )
        probs = (
            self.prob_single_query,
            self.prob_comparison_query,
            self.prob_union_query,
            self.prob_callsub_query,
            self.prob_yesno_query,
        )
        method = random.choices(queries, weights=probs, k=1)[0]
        return method()
