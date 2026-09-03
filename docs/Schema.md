# Graph Schema

The graph schema file, in json format, defines the specifications of the properties, relations, and node classes in the knowledge graph. The schema file is passed in input and only the properties, relations, and node classes defined in the schema are used to generate queries. Any others that may exist in the knowledge graph are ignored and will not appear in any of the generated queries. We show a schema template example [here](../templates/template_schema.json).

For each entry a description field needs to be filled with the natural language realization that will be used to create the proto-nl question for each query. We now look at each entry type.

## Node Classes

![Schema classes image](imgs/schema_classes.png)

The different node classes are saved as a dictionary where the key represents the name of the class in the knowledge graph. The description field contains the natural language realization that will be used to create the proto-nl question for each query. The properties field contains the specifications of all properties, if any, available for that class.

## Relations

![Schema relations image](imgs/schema_relations.png)

The relations are saved as a list of dictionaries. The label entry defines the name of the 	relation in the knowledge graph. The domain and range entries specify the type of node classes that the relation connects. A graph can have multiple relations with the same node, each connecting different node types as domain and ranges. Effectively the triplet label-domain-range identifies a unique relation. 

Additionally, each relation allows for an optional extra boolean field: `is_countable`. If set to true, answers with the count aggregator can be applied to this relation. This field can be enabled/disabled in the config file.

## Properties


![Schema relations image](imgs/schema_properties.png)

Both nodes and relations contain an entry listing their properties as a dictionary. If no properties exist, the dictionary is empty. Each key in the dictionary corresponds to the property name as it appears in the Neo4j graph. Each property includes a description field and a type field (e.g., string or integer). You can see all supported types [here](SupportedFeatures.md).

Additionally, each property can include optional boolean entries (true/false). If an entry is omitted, it defaults to false. Some of these entries can also be enabled/disabled in the [config](ConfigParameters.md). The following list shows all possible additional entries:
- `is_identifier`: if set to true it indicates that the property value identifies a node. For example an id, the name of a company or a phone number. Setting this flag is important as it prevents the generation of nonsensical queries.
- `is_name`: signals if the property can be used as the name for that node. For example a node of type country with property “name” set to is_name: true will produce smoother proto-NLs of the form “the capital of Germany” instead of “the capital of the country with name that is Germany”.
- `casting`: should be set to true if a property is stored as a string in the Knowledge Graph but represents a different type. This will automatically cast the property to the correct type, enabling all relevant operations for that type.
- `is_orderable`: indicates whether the property is intended to be sorted (provided it is a compatible type, such as a date or numeric value). When set to true, the property can be used in max, min, and order by operations.
- `orderable_string`: when set to true alongside is_orderable, this allows string-type properties to be sorted.
- `is_averageable`: indicates whether the property can be used in AVG operations (provided it is a compatible numeric type).
- `is_summable`: indicates whether the property can be used in SUM operations (provided it is a compatible numeric type).
- `is_string_matchable`: indicates whether string-type properties are eligible for string matching operations, such as CONTAINS, ENDS_WITH, and STARTS_WITH.
- `is_nullable`: signals whether to have queries that specifically ask for this property to be null
- `is_nullable_not`: signals whether to have queries that specifically ask for this property to be not null
