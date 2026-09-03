# Method Overview

We now provide a brief overview of how our method generates question-query pairs for a specific Knowledge Graph (KG).

We begin by randomly generating a structure we call a tree pattern.

<img src="imgs/pattern_1.png" alt="Tree pattern" style="width: 30%; max-width: 30%; height: auto;">

This structure consists of a tree composed of nodes and edges, with a single node at the top referred to as the root node. The tree pattern represents the structural shape of a Cypher query. The example in the figure above corresponds to the following query:

```cypher
MATCH (x1)-[]-(x2)-[]-(x3)
MATCH (x1)-[]-(x4)
RETURN …
```


Next, we assign specific node labels and relationship types to the pattern, ensuring compatibility with the schema of the target Knowledge Graph.

<img src="imgs/pattern_2.png" alt="Tree pattern" style="width: 30%; max-width: 30%; height: auto;">

The query now becomes:
```cypher
MATCH (x1:Crime)-[:OCCURRED_AT]-(x2:Location)-[:RESIDENCE_OF]-(x3:Person)
MATCH (x1:Crime)-[:INVOLVED_IN]-(x4:Vehicle)
RETURN …
```

We then populate property values for some of the nodes. This is achieved by querying the Knowledge Graph and selecting specific values from the returned results.

<img src="imgs/pattern_3.png" alt="Tree pattern" style="width: 30%; max-width: 30%; height: auto;">

This process yields the final Cypher query:
```cypher
MATCH (x1:Crime WHERE x1.type=robbery)-[:OCCURRED_AT]-(x2:Location)-[:RESIDENCE_OF]-(x3:Person WHERE x3.surname=Smith)
MATCH (x1:Crime)-[:INVOLVED_IN]-(x4:Vehicle WHERE x4.model=Audi)
RETURN x1
```


Once the Cypher query is established, we generate the associated natural language question.


<img src="imgs/protonl.png" alt="Tree pattern" style="width: 50%; max-width: 50%; height: auto;">

We follow a deterministic procedure to construct a sentence step-by-step. Each node and relationship is mapped to predefined snippets of natural language realization specified in the [graph schema](Schema.md). This results in a sentence we refer to as Proto-NL.

While the Proto-NL accurately represents the meaning of the query, it often sounds artificial or unnatural. Therefore, the next step involves paraphrasing this sentence using a Large Language Model.

For example, prompting an LLM to paraphrase the Proto-NL might yield:
```text
What are the robberies that happened at the residence of anyone surnamed Smith and that involved Audi vehicles?
```

By coupling this final natural language question with the generated Cypher query, we create a complete question-query pair for the specific Knowledge Graph. By repeating this random generation process multiple times, we can produce a large dataset of samples. View the list of supported Cypher features that can be generated [here](SupportedFeatures.md).
