# Automatic Text-to-Cypher Knowledge Graph Data Generation

This repository contains the code to generate question-query pairs for **Text-to-Cypher** tasks, starting from a specific Neo4j knowledge graph. This is the official implementation of the method described [here](https://arxiv.org/abs/2606.14325) and [here](https://aclanthology.org/2025.findings-acl.524/).

## Usage

We provide instructions on how to use the code [here](docs/Example.md) along with an example, while we provide a brief explanation of the method [here](docs/Method.md). 
A list of the supported Cypher features can be found [here](docs/SupportedFeatures.md).

The second step of the method consists in paraphrasing and then filtering, we report example prompts [here](templates/prompt_paraphrasing.txt) and [here](templates/prompt_filtering.txt).

The code is written in Python and runs on CPU. It requires an active connection to a Neo4j graph database endpoint.

We recommend creating a dedicated Conda environment:

```bash
conda create -n cyquark python=3.9
conda activate cyquark
```

Install the necessary packages using pip:
```bash
pip install -r requirements.txt
```

## Paper Data
You can find code, data and predictions [here](https://github.com/interact-erc/Text-To-Cypher-knowledge-graph-data-generation/releases/download/v1.0.0/CYQUARK_camera_ready_files_v1.zip) for the paper _Achieving Precise Text-To-Cypher Via Grounded Knowledge Graph Data Generation_


## Citations

If you use or find our resource useful please cite:

```
@misc{cazzaro2026achievingprecisetexttocyphergrounded,
      title={Achieving Precise Text-To-Cypher Via Grounded Knowledge Graph Data Generation}, 
      author={Francesco Cazzaro and Jessica Lennon and Ariadna Quattoni},
      year={2026},
      eprint={2606.14325},
      archivePrefix={arXiv},
      primaryClass={cs.CL},
      url={https://arxiv.org/abs/2606.14325}, 
}
```

```
@inproceedings{cazzaro-etal-2025-spot,
    title = "{SPOT}: Zero-Shot Semantic Parsing Over Property Graphs",
    author = "Cazzaro, Francesco  and
      Kleindienst, Justin  and
      Gomez, Sofia M{\'a}rquez  and
      Quattoni, Ariadna",
    editor = "Che, Wanxiang  and
      Nabende, Joyce  and
      Shutova, Ekaterina  and
      Pilehvar, Mohammad Taher",
    booktitle = "Findings of the Association for Computational Linguistics: ACL 2025",
    month = jul,
    year = "2025",
    address = "Vienna, Austria",
    publisher = "Association for Computational Linguistics",
    url = "https://aclanthology.org/2025.findings-acl.524/",
    pages = "10057--10073",
    ISBN = "979-8-89176-256-5",
    abstract = "Knowledge Graphs (KGs) have gained popularity as a means of storing structured data, with property graphs, in particular, gaining traction in recent years. Consequently, the task of semantic parsing remains crucial in enabling access to the information in these graphs via natural language queries. However, annotated data is scarce, requires significant effort to create, and is not easily transferable between different graphs. To address these challenges we introduce SPOT, a method to generate training data for semantic parsing over Property Graphs without human annotations. We generate tree patterns, match them to the KG to obtain a query program, and use a finite-state transducer to produce a proto-natural language realization of the query. Finally, we paraphrase the proto-NL with an LLM to generate samples for training a semantic parser. We demonstrate the effectiveness of SPOT on two property graph benchmarks utilizing the Cypher query language. In addition, we show that our approach can also be applied effectively to RDF graphs."
}
```


