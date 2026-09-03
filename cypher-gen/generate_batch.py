import argparse
import random
import csv
import yaml
from box import Box
from pattern_generator import PatternGenerator, QueryPatternsProvider
from query_writer import CypherMasterQueryWriter
from grounder import MasterGrounder
from nl_provider import JSONSchemaCypherNLProvider
from filter import filtering_is_query_valid
from tqdm import tqdm


def write_sample(query, writer, args):
    q = writer.write_query(query)
    nl = writer.write_proto_nl(query)
    q_type = query.get_query_type()
    sample = {
        "cypher_query": q,
        "question": nl,
        "type": q_type,
    }
    if args.save_query_info:
        query_string = query.to_string()
        sample["query_string"] = query_string
    if args.save_anon_query:
        query.ground_anonymously(force=True)
        anon_query_string = writer.write_query(query)
        sample["anon_query"] = anon_query_string
    return sample


def main(args):

    with open(args.config) as f:
        config = yaml.safe_load(f)
        config = Box(config)

    pattern_generator = PatternGenerator()
    base_patterns = pattern_generator.generate_patterns(
        config.max_nodes_per_graph, config.min_nodes_per_graph
    )
    pattern_provider = QueryPatternsProvider(base_patterns, pattern_generator)
    pattern_provider.set_params_from_config(config)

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

    samples = []

    for _ in tqdm(range(config.num_query_patterns)):
        try:
            raw_query = pattern_provider.get_next_query()
            # graph = copy.deepcopy(graph_orig)
            is_grounded = False
            num_retries = 0

            # q = writer.write_query(raw_query)

            while not is_grounded and num_retries < config.max_query_retries:
                num_retries += 1
                is_grounded, queries = grounder.ground_query(raw_query)

            if is_grounded:
                if not args.disable_filtering:
                    queries = [
                        q
                        for q in queries
                        if filtering_is_query_valid(
                            q, q.get_query_type(), query_already_loaded=True
                        )
                    ]
                for query in queries:
                    sample = write_sample(query, writer, args)
                    samples.append(sample)
        except Exception as e:
            print(e)

    if args.output_file and len(samples) > 0:
        with open(args.output_file, mode="w", newline="") as file:
            fieldnames = samples[0].keys()
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(samples)

    print(f"Total produced samples: {len(samples)}")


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
        "--seed",
        type=int,
        help="random seed",
    )
    parser.add_argument(
        "--disable-filtering",
        action="store_true",
        help="disable post generation filtering",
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
