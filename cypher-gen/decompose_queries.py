import argparse
import random
import yaml
from box import Box
from tqdm import tqdm
from query_writer import CypherMasterQueryWriter, CypherSingleQueryWriter
from grounder import MasterGrounder
from nl_provider import JSONSchemaCypherNLProvider
import csv
import copy
from query import load_query_from_string
from query import SingleQuery, UnionQuery, ComparisonQuery, CallSubQuery, YesNoQuery
from generate_batch import write_sample
from graph import Property
from filter import filtering_is_query_valid


def remove_node(graph):
    rem_node = graph.nodes.pop()  # remove last node
    # remove all relations
    affected_nodes = []
    unaffected_rels = []
    for rel in graph.relations:
        if rel.in_node.id == rem_node.id:
            rel.out_node.relations.remove(rel)
            affected_nodes.append(rel.out_node)
        elif rel.out_node.id == rem_node.id:
            rel.in_node.relations.remove(rel)
            affected_nodes.append(rel.in_node)
        else:
            unaffected_rels.append(rel)
    graph.relations = unaffected_rels
    # remove loop relation:
    if graph.loop_relation:
        if rem_node.id in [
            graph.loop_relation.in_node.id,
            graph.loop_relation.out_node.id,
        ]:
            graph.loop_relation = None
    # update node is_edge_node property
    for node in affected_nodes:
        if node.id != 0:
            if len(node.relations) > 1:
                node.is_edge_node = False
            else:
                node.is_edge_node = True
    # update answers
    unaffected_answers = []
    for answer in graph.answers:
        affects = False
        if (not answer.relation_answer) and answer.node_id == rem_node.id:
            affects = True
        if answer.relation_answer:
            relation = next(
                (i for i in graph.relations if i.id == answer.node_id), None
            )
            if not relation:
                affects = True
        if (
            answer.outer_aggregator_target_node_id
            and answer.outer_aggregator_target_node_id >= len(graph.nodes)
        ):
            affects = True
        if not affects:
            unaffected_answers.append(answer)
    graph.answers = unaffected_answers
    return [i.id for i in affected_nodes]


def write_to_reground_query(graph, grounder, nodes_to_ground):
    query = SingleQuery()
    query.graph = graph

    # in case there is a WITH we need the nodes_to_ground to be carried on, so temporarily modify answers
    answers = copy.deepcopy(query.graph.answers)
    for node in nodes_to_ground:
        if not any(
            node.id == a.node_id and not a.relation_answer for a in graph.answers
        ):
            query.graph.set_answer(node.id)
    # add 0 just in case (risk an error in grounder._get_query_with_limit_offset otherwise)
    if not any(0 == a.node_id and not a.relation_answer for a in graph.answers):
        query.graph.set_answer(0)

    for answer in query.graph.answers:
        answer.aggregator_name = None
        answer.outer_aggregator_name = None  # otherwise it might results in problems

    query_writer = CypherSingleQueryWriter(
        query,
        classes=grounder.graph_grounder.classes,
        relations=grounder.graph_grounder.relations,
    )
    cypher_query = query_writer.write_query()

    query.graph.answers = answers  # restore answers in graph

    cq = cypher_query.split("\n")
    if cq[-1].startswith("LIMIT"):
        cq = cq[:-1]
    if cq[-1].startswith("ORDER"):
        cq = cq[:-1]

    ret = "RETURN"
    for node in nodes_to_ground:
        ret += f" {graph.variable_name}{node.id},"
    cq[-1] = ret.removesuffix(",")
    cypher_query = "\n".join(cq)
    return cypher_query


def ground_graph_affected_nodes(graph, affected_nodes_ids, grounder):
    nodes_to_ground = []
    for an_id in affected_nodes_ids:
        node = next(i for i in graph.nodes if i.id == an_id)
        if node.properties:
            continue
        if not node.is_edge_node:
            continue
        # TODO if it has aggregator maybe we do not need to ground
        nodes_to_ground.append(node)

    # edge case, only node 0 in the query without properties
    if len(graph.nodes) == 1 and not graph.nodes[0].properties:
        nodes_to_ground = [graph.nodes[0]]

    if not nodes_to_ground:
        return True

    cypher_query = write_to_reground_query(graph, grounder, nodes_to_ground)
    try:
        cypher_query = grounder.graph_grounder._get_query_with_limit_offset(
            cypher_query, graph.variable_name
        )
        results = grounder.graph_grounder._execute_query(cypher_query)
    except Exception as e:
        # TODO remove this print exception
        print(e)
        results = []

    if not results:
        return False

    # props to be instantiated
    props = [[] for _ in graph.nodes]
    for p, node in zip(props, graph.nodes):
        if any(node.id == n.id for n in nodes_to_ground):
            prop = Property(node.id)
            prop.name = "PROP"
            p.append(prop)
    infos = {
        "answers": [],
        "aggregators": [[] for _ in graph.nodes],
        "rel_aggregators": [[] for _ in graph.relations],
        "node_properties": props,
        "rel_properties": [[] for _ in graph.nodes],
    }

    res = random.choice(results)

    answers = graph.answers  # _add_and_ground_elements erase them
    valid_ground = grounder.graph_grounder._add_and_ground_elements(res, graph, infos)
    graph.answers = answers
    valid_g = grounder.graph_grounder._ground_additional_graph_params(res, graph)
    if not valid_g:
        return valid_g

    return valid_ground


def get_decomposed_graph(graph, min_nodes=1):
    graphs = []
    current_graph = graph
    previous_aff_nodes_ids = []
    while len(current_graph.nodes) > min_nodes:
        current_graph = copy.deepcopy(current_graph)
        aff_nodes_ids = remove_node(current_graph)
        # update affected nodes with previous ones if still in the graph
        for i in previous_aff_nodes_ids:
            if i not in aff_nodes_ids:
                if any(i == j.id for j in current_graph.nodes):
                    aff_nodes_ids.append(i)

        sample = {"graph": copy.deepcopy(current_graph), "aff_nodes_ids": aff_nodes_ids}
        graphs.append(sample)
        previous_aff_nodes_ids = aff_nodes_ids

    return graphs


def decompose_single_query(query, grounder):
    samples = []

    q = copy.deepcopy(query)
    dec_graphs = get_decomposed_graph(q.graph)

    for dec_g in dec_graphs:
        graph = dec_g["graph"]
        valid_ground = ground_graph_affected_nodes(
            graph, dec_g["aff_nodes_ids"], grounder
        )
        if valid_ground:
            new_q = SingleQuery()
            new_q.graph = graph
            samples.append(new_q)

    return samples


def decompose_union_query(query, grounder):
    samples = []
    q = copy.deepcopy(query)

    decomposed_graphs = []
    for gr in q.graphs:
        valid_graphs = []
        dec_graphs = get_decomposed_graph(gr)

        for dec_g in dec_graphs:
            graph = dec_g["graph"]
            valid_ground = ground_graph_affected_nodes(
                graph, dec_g["aff_nodes_ids"], grounder
            )
            if valid_ground:
                valid_graphs.append(graph)
        decomposed_graphs.append(valid_graphs)

    min_length = min(len(sublist) for sublist in decomposed_graphs)
    for i in range(min_length):
        new_q = UnionQuery()
        new_q.graphs = [j[i] for j in decomposed_graphs]
        new_q.return_graph = copy.deepcopy(q.return_graph)
        # TODO check nodes of return graph (right now it should only be node 0 though)
        samples.append(new_q)

    return samples


def decompose_comparison_query(query, grounder):
    samples = []
    q = copy.deepcopy(query)

    decomposed_graphs = []
    for gr in q.graphs:
        valid_graphs = []
        dec_graphs = get_decomposed_graph(gr)

        for dec_g in dec_graphs:
            graph = dec_g["graph"]
            valid_ground = ground_graph_affected_nodes(
                graph, dec_g["aff_nodes_ids"], grounder
            )
            if valid_ground:
                valid_graphs.append(graph)
        decomposed_graphs.append(valid_graphs)

    min_length = min(len(sublist) for sublist in decomposed_graphs)
    for i in range(min_length):
        new_q = ComparisonQuery()
        new_q.graphs = [j[i] for j in decomposed_graphs]
        new_q.comparison_properties = copy.deepcopy(q.comparison_properties)
        new_q.comparison_operator = copy.deepcopy(q.comparison_operator)
        new_q.comparison_datatype = copy.deepcopy(q.comparison_datatype)
        new_q.return_operation = copy.deepcopy(q.return_operation)
        # TODO check nodes of comparison properties (right now it should only be node 0 though)
        samples.append(new_q)

    return samples


def decompose_subcall_query(query, grounder):
    samples = []

    q = copy.deepcopy(query)
    dec_graphs = get_decomposed_graph(q.graph, min_nodes=len(q.passed_nodes_ids))
    valid_graphs = []
    for dec_g in dec_graphs:
        graph = dec_g["graph"]
        valid_ground = ground_graph_affected_nodes(
            graph, dec_g["aff_nodes_ids"], grounder
        )

        if valid_ground:
            valid_graphs.append(graph)

    dec_sub_graphs = get_decomposed_graph(
        q.sub_graph, min_nodes=len(q.passed_nodes_ids) + 1
    )
    valid_sub_graphs = []
    for dec_g in dec_sub_graphs:
        graph = dec_g["graph"]
        valid_ground = ground_graph_affected_nodes(
            graph, dec_g["aff_nodes_ids"], grounder
        )
        if len(graph.answers) == 0:
            valid_ground = False
        if valid_ground:
            valid_sub_graphs.append(graph)

    min_length = len(valid_graphs)
    if len(valid_sub_graphs) < min_length:
        min_length = len(valid_sub_graphs)

    for i in range(min_length):
        new_q = CallSubQuery()
        new_q.graph = valid_graphs[i]
        new_q.sub_graph = valid_sub_graphs[i]
        new_q.passed_nodes_ids = copy.deepcopy(q.passed_nodes_ids)
        new_q.subquery_ret_variable_name = copy.deepcopy(q.subquery_ret_variable_name)

        # TODO can/should we remove one of the following two?
        new_q.passed_nodes_ids = [
            j
            for j in new_q.passed_nodes_ids
            if any(j == k.id for k in new_q.sub_graph.nodes)
        ]
        new_q.passed_nodes_ids = [
            j
            for j in new_q.passed_nodes_ids
            if any(j == k.id for k in new_q.graph.nodes)
        ]

        samples.append(new_q)

    return samples


def decompose_yesno_query(query, grounder):
    samples = []

    q = copy.deepcopy(query)
    dec_graphs = get_decomposed_graph(q.graph)

    for dec_g in dec_graphs:
        graph = dec_g["graph"]
        valid_ground = ground_graph_affected_nodes(
            graph, dec_g["aff_nodes_ids"], grounder
        )
        if valid_ground:
            new_q = YesNoQuery()
            new_q.graph = graph
            new_q.graph.answers = []
            new_q.condition_prop = copy.deepcopy(q.condition_prop)
            samples.append(new_q)

    return samples


def decompose_query(query, query_type, grounder):
    samples = [query]
    q = copy.deepcopy(query)

    if query_type.startswith("single_query"):
        samples += decompose_single_query(q, grounder)
    elif query_type.startswith("union_query"):
        samples += decompose_union_query(q, grounder)
    elif query_type.startswith("comparison_query"):
        samples += decompose_comparison_query(q, grounder)
    elif query_type.startswith("subcall_query"):
        samples += decompose_subcall_query(q, grounder)
    elif query_type.startswith("yesno_query"):
        samples += decompose_yesno_query(q, grounder)
    else:
        raise ValueError(f"attempt to decompose unsupported query type: {query_type}")

    return samples


def main(args):
    with open(args.config) as f:
        config = yaml.safe_load(f)
        config = Box(config)

    grounder = MasterGrounder(
        args.json_schema, uri=args.uri, user=args.user, password=args.password
    )
    grounder.set_config(config)
    writer = CypherMasterQueryWriter(
        classes=grounder.graph_grounder.classes,
        relations=grounder.graph_grounder.relations,
    )
    nl_provider = JSONSchemaCypherNLProvider(args.json_schema)
    writer.set_nl_provider(nl_provider)

    with open(args.input_file, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        data = [row for row in reader]

    unique_queries = set()
    decomposed_samples = []

    for i in tqdm(data):
        query = load_query_from_string(i["query_string"], i["type"])

        queries = decompose_query(query, i["type"], grounder)

        if not args.disable_filtering:
            queries = [
                q
                for q in queries
                if filtering_is_query_valid(
                    q, q.get_query_type(), query_already_loaded=True
                )
            ]

        samples = [write_sample(j, writer, args) for j in queries]

        # checking that it was loaded the same query
        # assert samples[0]["cypher_query"] == i["cypher_query"]
        # assert samples[0]["question"] == i["question"]

        for j in samples:
            if j["cypher_query"] not in unique_queries:
                unique_queries.add(j["cypher_query"])
                decomposed_samples.append(j)

    with open(args.output_file, mode="w", newline="") as file:
        fieldnames = decomposed_samples[0].keys()
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(decomposed_samples)

    print(f"Total samples: {len(decomposed_samples)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--json-schema", type=str, help="kg json schema path", required=True
    )
    parser.add_argument(
        "--config", type=str, help="path to config yaml file", required=True
    )
    parser.add_argument("--uri", type=str, help="neo4j uri", required=True)
    parser.add_argument("--user", type=str, help="neo4j user", required=True)
    parser.add_argument("--password", type=str, help="neo4j password", required=True)
    parser.add_argument(
        "--output-file",
        type=str,
        help="output file",
    )
    parser.add_argument(
        "--input-file",
        type=str,
        help="input file",
    )
    parser.add_argument(
        "--seed",
        type=int,
        help="random seed",
    )
    parser.add_argument(
        "--disable-filtering",
        action="store_true",
        help="disable post decomposition filtering",
    )
    parser.add_argument(
        "--save-anon-query", action="store_true", help="save anonymized query"
    )
    parser.add_argument(
        "--save-query-info", action="store_true", help="save query info"
    )
    args = parser.parse_args()

    if args.seed:
        random.seed(args.seed)

    main(args)
