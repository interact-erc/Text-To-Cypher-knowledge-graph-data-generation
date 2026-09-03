import argparse
import csv
from query import load_query_from_string
from utils import get_opposite_relation_node


def graph_has_unbounded_edge_same_answer_node_class(graph):
    # True if there is an edge node unbounded of the same class as the answer node.
    # We do allow it if it's just 3 nodes linear chain
    if len(graph.nodes) < 4:
        return False
    answer_node_class_type = graph.nodes[0].name
    for node in graph.nodes[1:]:
        if node.is_edge_node and not node.properties and not node.aggregators:
            if answer_node_class_type == node.name:
                return True
    return False


def recursive_inspect_node_parallel_rels(node, starting_rel_node_id):
    new_rels = []
    for rel in node.relations:
        if (
            rel.in_node.id != starting_rel_node_id
            and rel.out_node.id != starting_rel_node_id
        ):
            new_rels.append(rel)
    if len(new_rels) == 0:
        return False

    # check
    rel_by_types = {}
    for rel in new_rels:
        rel_key = get_opposite_relation_node(rel, node)
        rel_key = f"{rel.name}_{rel_key.name}"
        if rel_key in rel_by_types:
            rel_by_types[rel_key] += [rel]
        else:
            rel_by_types[rel_key] = [rel]

    for key in rel_by_types.keys():
        same_rels = rel_by_types[key]
        if len(same_rels) > 1:
            has_bounded = False
            has_unbounded = False
            for r in same_rels:
                dest_node = get_opposite_relation_node(r, node)
                if (
                    dest_node.is_edge_node
                    and not dest_node.properties
                    and not dest_node.aggregators
                ):
                    has_unbounded = True
                else:
                    has_bounded = True
            if has_bounded and has_unbounded:
                return True

    # recursive check
    for rel in new_rels:
        dest_node = get_opposite_relation_node(rel, node)
        check = recursive_inspect_node_parallel_rels(dest_node, node.id)
        if check:
            return True
    return False


def graph_has_parallel_same_rel_unbounded_node(graph):
    # True if a node has two parallel relations of the same type, one goes to one node that is edge and unbounded
    # the other to same node type that is either bounded or has further rels
    answer_node = graph.nodes[0]
    return recursive_inspect_node_parallel_rels(answer_node, -1)


def is_graph_valid(graph):

    # TODO Do we want this filter or not!?!?
    if graph_has_unbounded_edge_same_answer_node_class(graph):
        return False

    if graph_has_parallel_same_rel_unbounded_node(graph):
        return False

    return True


def is_single_query_valid(query):
    return is_graph_valid(query.graph)


def is_union_query_valid(query):
    for gr in query.graphs:
        if not is_graph_valid(gr):
            return False
    return True


def is_comparison_query_valid(query):
    for gr in query.graphs:
        if not is_graph_valid(gr):
            return False
    return True


def is_subcall_query_valid(query):
    if not is_graph_valid(query.graph):
        return False
    if not is_graph_valid(query.sub_graph):
        return False
    return True


def is_yesno_query_valid(query):
    return is_graph_valid(query.graph)


def filtering_is_query_valid(query, query_type, query_already_loaded=False):
    if not query_already_loaded:
        query = load_query_from_string(query, query_type)

    if query_type.startswith("single_query"):
        return is_single_query_valid(query)
    elif query_type.startswith("union_query"):
        return is_union_query_valid(query)
    elif query_type.startswith("comparison_query"):
        return is_comparison_query_valid(query)
    elif query_type.startswith("subcall_query"):
        return is_subcall_query_valid(query)
    elif query_type.startswith("yesno_query"):
        return is_yesno_query_valid(query)
    else:
        raise ValueError(f"attempt to filter unsupported query type: {query_type}")


def main(args):
    with open(args.input_file, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        data = [row for row in reader]

    filtered_data = []
    for sample in data:
        if filtering_is_query_valid(sample["query_string"], sample["type"]):
            filtered_data.append(sample)

    if filtered_data:
        with open(args.output_file, mode="w", newline="") as file:
            fieldnames = filtered_data[0].keys()
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(filtered_data)

    print(f"Total initial samples: {len(data)}")
    print(f"Total final samples: {len(filtered_data)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output-file",
        type=str,
        help="output file path",
    )
    parser.add_argument(
        "--input-file",
        type=str,
        help="input file path",
    )
    args = parser.parse_args()

    main(args)
