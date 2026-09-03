# Example Usage

We will now demonstrate the intended workflow of the library using an example.

The first step is to load and run the target knowledge graph in Neo4j. After this, we must create the JSON graph schema file. We provide an example [here](../templates/template_schema.json) that can be used as a starting template, as well as a script [here](../schema_utils/create_advanced_spot_cypher_schema_from_graph.py) to generate the template from the running KG.

<img src="imgs/schema_empty.png" alt="Tree pattern" style="width: 40%; max-width: 40%; height: auto;">

We then need to fill in the fields and add any optional entries as desired (see [here](Schema.md)). This process can also be automated using an LLM.

<img src="imgs/schema_filled.png" alt="Tree pattern" style="width: 40%; max-width: 40%; height: auto;">

Once the schema is ready, we can run the generation process. First, we have to set the proper parameters in the config.yaml file. In this example, we will only mention some of the most fundamental ones. For a full discussion of the parameters, see [here](ConfigParameters.md).

<img src="imgs/config_1.png" alt="Tree pattern" style="width: 40%; max-width: 40%; height: auto;">

First, we set the num_query_patterns parameter to 10; this is a small number, but we just want a test run to ensure that everything is in order. This determines how many Cypher query patterns the program will attempt to ground. This does not mean it will produce exactly 10 samples; it might produce fewer (if it is unable to ground some) or more (since it tries multiple groundings per pattern). We also decide on the maximum number of nodes in a query, let’s set that to 4, and determine which kind of queries we want to generate. For example, if we want mostly single queries and do not want sub-call queries, we set the probabilities accordingly.

<img src="imgs/config_2.png" alt="Tree pattern" style="width: 40%; max-width: 40%; height: auto;">

Since we have filled the schema with optional entries for some of the properties, we enable them for use. If we don’t, all operations on the compatible type properties will be applied without distinction.

<img src="imgs/config_3.png" alt="Tree pattern" style="width: 40%; max-width: 40%; height: auto;">

Among the other options, we decide on the maximum number of items a query should return. Let’s say we choose three, and we set answers_max_number to that. We also set the probabilities for what is returned according to our preferences, for example, whether it returns a property, a whole node, a relation, an aggregator, and so on.


Once we are happy with the settings, we run the generation using the following command:

```bash
python cypher-gen/generate_batch.py --uri [neo4j uri] --user [user] --password  [password] --json-schema path/to/schema.json --output-file generation.csv --config config/config.yaml --seed 12345 --save-query-info
```

Once the queries have been generated, we run the decomposition process using the output CSV file as input (note that the decomposition process only works if we used the --save-query-info flag).

```bash
python cypher-gen/decompose_queries.py --uri [neo4j uri] --user [user] --password  [password] --json-schema path/to/schema.json --config config/config.yaml --seed 12345 --input-file generation.csv --output-file decomposed_generation.csv
```

After this command finishes running, the generation is complete. We can now paraphrase each proto-nl using an LLM to achieve more fluent questions. For this step, we provide a general prompt [here](../templates/prompt_paraphrasing.txt), though note that tailoring the prompt to the specifics of the target KG will usually yield better results.

After paraphrasing, we recommend a filtering step, using an LLM to decide which samples to keep and which to discard. We provide a general prompt [here](../templates/prompt_filtering.txt) for this purpose. As before, we note that tailoring the prompt for your specific use case will result in better filtering.
