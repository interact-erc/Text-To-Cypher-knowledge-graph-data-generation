# Config Parameter Descriptions

We present a description of each parameter in the [configuration file](../config/config.yaml). We follow the same order as they appear in the file. In square brackets we specify what constraints the parameter must abide.

- `num_query_patterns`: [int>=1] Number of query patterns to generate and attempt to ground. This does not mean that exactly 10 samples will be produced; it might be fewer (if it is unable to ground some) or more (since it tries multiple groundings per pattern). 
- `max_query_retries`: [int>=1]  If the program fails to ground a query pattern, it will retry up to max_query_retries number of times.
- `max_nodes_per_graph`: [min_nodes_per_graph<=int<=8] The maximum number of nodes in a single query. The maximum is 8, if set to more than that the program might not finish.
- `min_nodes_per_graph`: [1<=int<=max_nodes_per_graph] The minimum number of nodes in a single query.

### Query type

The following group of parameters specifies probabilities that are considered relative to one another, so they should sum to 1. (Disclaimer: in practice, the values are summed and normalized, so using 0.3 and 0.7 is equivalent to using 3 and 7; values greater than 1 are allowed.)

- `prob_generating_single_query`: [0<=float<=1]  Probability of attempting to generate a single query
- `prob_generating_comparison_query`: [0<=float<=1]  Probability of attempting to generate a comparison query
- `prob_generating_union_query`: [0<=float<=1]  Probability of attempting to generate a union query
- `prob_generating_call_sub_query`: [0<=float<=1]  Probability of attempting to generate a call sub query
- `prob_generating_yesno_query`: [0<=float<=1]  Probability of attempting to generate a yes/no query

### Forcing

- `force_class`: [null / list of string] Set this to null to ignore it. This parameter forces a particular class to be used in at least one node of the generated query. For example, setting it to [Person] ensures that every query contains a node of type Person. If multiple classes are provided (e.g., [Person, Car]), then at least one of them will appear in each query. The strings must correspond to classes defined in the schema.
- `force_relation`: [null / list of string] Set this to null to ignore it. This parameter forces a particular relation to be used in the generated queries. For example, setting it to [work_at] ensures that every query contains a relation of type work_at. If multiple relations are provided (e.g., [work_at, live_at]), then at least one of them will appear in each query. The strings must correspond to relations defined in the schema.

### Aggregators

- `prob_aggregator_node`: [0<=float<=1] Probability that a query contains an aggregator 
- `prob_aggregator_relation`: [0<=float<=1] Probability that, if a query contains an aggregator, the aggregator will be on a relation (instead of a node) 

The following group of parameters specifies probabilities that are considered relative to one another, so they should sum to 1. (Disclaimer: in practice, the values are summed and normalized, so using 0.3 and 0.7 is equivalent to using 3 and 7; values greater than 1 are allowed.)
- `prob_aggregator_sum`: [0<=float<=1] probability that an aggregator is of type sum
- `prob_aggregator_avg`: [0<=float<=1] probability that an aggregator is of type avg
- `prob_aggregator_count`: [0<=float<=1] probability that an aggregator is of type count
- `prob_aggregator_max`: [0<=float<=1] probability that an aggregator is of type max
- `prob_aggregator_min`: [0<=float<=1] probability that an aggregator is of type min

- `prob_count_aggregator_has_property`: [0<=float<=1] If there is a count aggregator in a query, this is the probability that the aggregator is on a property of a node instead of the whole node
- `aggregator_node_max_num`: [0<=float<=1] Maximum amount of aggregators on nodes for a query
- `prob_aggregator_node_multiple`: [0<=float<=1] If a query is set to have an aggregator, this is the probability that it has multiple aggregators instead of just one
- `prob_nested_aggregator`: [0<=float<=1] The probability that if a node has an aggregator, that aggregator is nested
- `prob_nested_order_aggr_no_constraint`: [0<=float<=1] If there is a nested aggregator where the outermost aggregator is of type MAX or MIN, this is the probability that the inner aggregator does not have a constraint. For example, if a node has the SUM aggregator and on top the aggregator MAX, this is the probability of whether the SUM has a constraint such as SUM > X.

### Single query

- `prob_loop_relation`: [0<=float<=1] Probability of having a loop relation. Normally, two nodes, a and b, are connected by a single relation going from a to b. In the case of a loop relation, there will also be an additional relation going from b to a.
- `prob_hop_relation`: [0<=float<=1] probability of a single query having an hop relation (e.g. -[*2..4]-)
- `hop_relation_min_limit`: [2<=int<=prob_hop_relation_has_max] Minimum is 2. In a hop relation written as  -[*x..y]-, x is the minimum hop. This parameter dictates the highest value x can take, so x will range from 2 to this limit.
- `prob_hop_relation_has_max`: [0<=float<=1] This is the probability that a hop relation has a maximum value. A hop relation with a maximum is written as [*2..4], while one without a maximum is written as [*2].
- `hop_relation_max_limit`: [int>=3] Minimum is 3. In a hop relation written as  -[*x..y]-, y is the maximum hop. This parameter dictates the highest value y can take.
- `prob_hop_relation_has_name`: [0<=float<=1] The probability that a hop relation specifies the relation name, e.g. [:KNOWS*2..4].
- `hop_relation_max_query_nodes`: [int>=1] Hop relations are only permitted for queries containing this number of nodes or fewer. Queries exceeding this limit will not have hop relations defined.

### Comparison query

- `comparison_query_operation_prob`: [0<=float<=1] Probability that a comparison query  returns a comparison operation, e.g. difference, sum, > ...
- `comparison_query_max_subgraphs`: [int>=2] The maximum number of single queries that compose a comparison query, the minimum is 2.

### Union query

- `union_query_max_subgraphs`: [int>=2] The maximum number of single queries that compose a union query, the minimum is 2.

### Subcall query

- `callsub_query_max_passed_nodes`: [int>=1] Maximum number of nodes passed from the external query to the internal one. Minimum is 1
- `callsub_query_sub_prob_aggregator_node`: [0<=float<=1] Probability that the sub query of a subcall query has an aggregator on a node.

###  Yes/No query

- `yesno_query_has_condition_prob`: [0<=float<=1] Probability that a yes/no query attempts to set a condition, e.g. age > 30. This means asking a yes no question about a condition rather than about existence.

### Schema
- `use_schema_field_string_matchable`: [True/False]. If true, string matchable constraints are only applied to properties where the schema specifies it (is_string_matchable field), if false they can be applied to any STRING property.
- `use_schema_field_is_orderable`: [True/False]. If true, min/max aggregators are only applied to properties where the schema specifies it (is_orderable field), if false they can be applied to any compatible datatype property.
- `use_schema_field_is_averageable`: [True/False]. If true, avg aggregators are only applied to properties where the schema specifies it (is_averageable field), if false they can be applied to any compatible datatype property.
- `use_schema_field_is_summable`: [True/False]. If true, sum aggregators are only applied to properties where the schema specifies it (is_summable field), if false they can be applied to any compatible datatype property.
- `use_schema_field_relation_is_countable`: [True/False]. If true, relations answers count aggregators are only applied to relations where the schema specifies it (is_countable field), If false they are compatible with any relation.


### Grounder
- `grounder_max_iterations`: [int>=1] This is an internal parameter of the grounder module. This defines the maximum number of iterations per graph to attempt grounding before the process is marked as unsuccessful (this happens for each max_query_retries).
- `grounder_max_res_iterations`: [int>=1] This is an internal parameter of the grounder module. When getting results from the knowledge graph, it determines how many sets of results to try before declaring a specific grounding iteration unsuccessful.


### Nodes and relations options
- `relations_max_same_type`: [int>=1] Maximum number of relations of the same type in a single query.
- `relations_max_same_type_parallel`: [int>=1] Maximum number of parallel relations of the same type (coming out of the same node).
- `relations_max_query_stacked`: [int>=1] maximum number of stacked relations in a query.
- `relations_max_relation_stacked`: [int>=1] maximum number of relations in a stacked relation.
- `prob_relation_stacked`: [0<=float<=1] probability that a relation is stacked.
- `prob_relation_stacked_any`: [0<=float<=1] probability that a stacked relation is any (-[]-) instead of specific stacked relation types (-[:A|B|C]-).
- `nodes_max_same_type`: [int>=1] Maximum number of nodes of the same type in a single query.
- `nodes_max_with_constraints`: [int>=1] maximum number of nodes in a single query with instantiated property constraints.
- `nodes_edge_max_without_constraints`: [int>=1] Maximum number of leaf nodes without an instantiated property in a single query.
- `nodes_max_constraints_single_node`: [int>=1] maximum number of instantiated properties on a single node.
- `prob_node_multiple_constraints`: [0<=float<=1] probability of having more than one instantiated property in a node selected to have instantiated properties.
- `prob_node_or_disjunction_constraint`: [0<=float<=1] probability that a node with multiple property constraints applies the OR disjunction (instead of AND).
- `prob_comparable_constraint`: [0<=float<=1] Probability that, if an instantiated property supports a comparable constraint (<,>,<=,>=), then a comparable constraint is chosen instead of equality (=).
- `prob_string_matchable_constraint`: [0<=float<=1] Probability that, if an instantiated property supports a string matching constraint (START WITH, ENDS WITH, CONTAINS), then a string matching constraint is chosen instead of equality (=).
- `prob_constraint_negation`: [0<=float<=1] Probability of an instantiated property having the NOT negation constraint.
- `prob_is_nullable_constraint`: [0<=float<=1] Probability of a property of having the IS NULL or IS NOT NULL constraint (for properties that support it).
- `answers_max_number`: [int>=1] maximum number of returned answers in a query.
- `prob_answer_return_property`: [0<=float<=1] probability of an answer node having a property associated (RETURN x.property instead of RETURN x). 
- `prob_answer_be_aggregator`: [0<=float<=1] probability of an answer having an aggregator (e.g. RETURN SUM(x.prop)).
- `prob_answer_be_nested_aggregator`: [0<=float<=1] probability of an answer being a nested aggregator answer.
- `prob_answer_be_relation`: [0<=float<=1] probability of an answer being a relation.
- `prob_answer_rel_be_aggregator`: [0<=float<=1] probability of a relation answer having an aggregator (e.g. RETURN SUM(r.prop)).
- `prob_answer_rel_be_nested_aggregator`: [0<=float<=1] probability of a relation answer being a nested aggregator answer.
- `prob_answer_count_aggr_property`: [0<=float<=1] probability that a returned answer with a count aggregator has a property (e.g. RETURN COUNT(DISTINCT x0.property) instead of RETURN COUNT(DISTINCT x0)).
- `prob_answer_return_node_aggregator`: [0<=float<=1] probability that if a node has an aggregator this gets added to the returned answers.
- `prob_group_by_prop_answer`: [0<=float<=1] probability of grouping by an answer property if the query conditions admit it.
- `prob_limit_answer`: [0<=float<=1] probability that the query has a limit return statement (e.g. RETURN x LIMIT 5)
- `limit_answer_max`: [int>=1] maximum value of the limit return in a limit return statement.
- `avoid_mix_whole_prop_answers`: [True/False] If True it does not allow returning a whole node and also a property of it (e.g. RETURN x0, x0.age).
- `avoid_return_aggregator_same_node`: [True/False] If True it does not allow returning a node (or a node property) and an aggregator on the same node (e.g RETURN x0, MIN(x0.age), however it allows RETURN x0, MIN(x1.age))
- `identifier_properties_only_in_edge_nodes`: [True/False] set whether properties with the is_identifier field set to true can only be grounded on leaf nodes.
- `no_identifier_property_in_answer_node`: [True/False] An identifier property is not instantiated if a node (or a property of its) is returned as an answer.
- `scale_comparable_constraints`: [True/False] If a property is instantiated with a comparable constraint, meaning for example prop > 3123.29  or prop < 1978, then instead of keeping the value of the node (which is the value returned from the KG) we scale it up or down, in the example something like prop > 3100  and prop < 1985. The possible properties affected are those with numbers, dates and times.
- `scale_number_max_percentage`: [1<=int<=100] If scale_comparable_constraints is set to True, when scaling the value of a property of type integer or float, we will scale at maximum to a number which difference is scale_number_max_percentage of the value.
- `scale_date_max_days_offset`: [int>=1] If scale_comparable_constraints is set to True, when scaling the value of a property of type date, datetime or localdatetime, we will scale it at maximum scale_date_max_days_offset days from the date. 
- `scale_float_smart_round`: [True/False] If scale_comparable_constraints is set to True, when scaling the value of a property of type float, we will try to round it smartly. e.g. if the original value is 3432.000 and we scale it to 3429.32121431 we round it to 3429.0
- `grounder_datetime_reset_time`: [True/False] If scale_comparable_constraints is set to True, when scaling the value of a property of type datetime or localdatetime we set hours, minutes and seconds to zero.
- `prob_count_optional_match`: [0<=float<=1] Probability to use OPTIONAL MATCH if there is a leaf node that has a count answer on it and there are no other answers with aggregators in the query and there is at least another answer.

### Aggregator answers


The following group of parameters specifies probabilities that are considered relative to one another, so they should sum to 1. (Disclaimer: in practice, the values are summed and normalized, so using 0.3 and 0.7 is equivalent to using 3 and 7; values greater than 1 are allowed.)
- `prob_answer_aggr_is_sum`: [0<=float<=1] Probability that if an answer has an aggregator this is of type sum.
- `prob_answer_aggr_is_avg`: [0<=float<=1] Probability that if an answer has an aggregator this is of type avg.
- `prob_answer_aggr_is_count`: [0<=float<=1] Probability that if an answer has an aggregator this is of type count.
- `prob_answer_aggr_is_max`: [0<=float<=1] Probability that if an answer has an aggregator this is of type max.
- `prob_answer_aggr_is_min`: [0<=float<=1] Probability that if an answer has an aggregator this is of type min. 

The following group of parameters specifies probabilities that are considered relative to one another, so they should sum to 1. (Disclaimer: in practice, the values are summed and normalized, so using 0.3 and 0.7 is equivalent to using 3 and 7; values greater than 1 are allowed.)
- `prob_answer_rel_aggr_is_sum`: [0<=float<=1] Probability that if a relation answer has an aggregator this is of type sum.
- `prob_answer_rel_aggr_is_avg`: [0<=float<=1] Probability that if a relation answer has an aggregator this is of type avg.
- `prob_answer_rel_aggr_is_count`: [0<=float<=1] Probability that if a relation answer has an aggregator this is of type count.
- `prob_answer_rel_aggr_is_max`: [0<=float<=1] Probability that if a relation answer has an aggregator this is of type max.
- `prob_answer_rel_aggr_is_min`: [0<=float<=1] Probability that if a relation answer has an aggregator this is of type min. 

### Aggregators max min
- `aggr_max_min_top_n`: [True/False] If true it allows queries with a max or min aggregator to ask for the top N results instead of the maximum or minimum. This only triggers if there is no answer with the max, min or count aggregator, otherwise the query makes no sense.
- `aggr_max_min_top_n_prob`: [0<=float<=1] probability that top N is chosen instead of top 1 if aggr_max_min_top_n is True. 
- `aggr_max_min_top_n_max`: [int>=1] max value of top N given that aggr_max_min_top_n is True.
- `aggr_max_min_top_n_infinite_prob`: [0<=float<=1] Given that top n has been selected for the min/max aggregator, then this is the probability that instead of top n it is just ordering by min/max (infinite n)


### Relation properties
- `prob_relation_constraint`: [0<=float<=1] probability to instantiate a property constraint for a relation in a query
- `relations_max_with_constraints`: [int>=0] maximum number of relations in a query with instantiated properties
- `relations_max_constraints_single_relation`: [int>=0] maximum number of instantiated properties on a single relation
- `prob_relation_multiple_constraints`: [0<=float<=1] probability of having more than one instantiated properties in a relation with instantiated properties

### Neo4j options
- `neo4j_transaction_timeout`: neo4j transaction timeout limit

### Property constraints string matching
The following group of parameters specifies probabilities that are considered relative to one another, so they should sum to 1.
- `prob_constraint_contains`: [0<=float<=1] probability that the string matching constraint CONTAINS is chosen. If the string is made up only of one word (as per whitespace divider) the CONTAINS constraint won't be applied
- `prob_constraint_starts_with`: [0<=float<=1] probability that the string matching constraint STARTS WITH is chosen.
- `prob_constraint_ends_with`: [0<=float<=1] probability that the string matching constraint ENDS WITH is chosen.
- `prob_constraint_starts_with_full_word`: [0<=float<=1] probability that, if the STARTS WITH constraint is selected, the value will be a full word instead of letters
- `prob_constraint_ends_with_full_word`: [0<=float<=1] probability that, if the ENDS WITH constraint is selected, the value will be a full word instead of letters

### Property constraints comparable
The following group of parameters specifies probabilities that are considered relative to one another, so they should sum to 1.
- `prob_constraint_greater`: [0<=float<=1] probability that, if a comparable constraint is selected, that constraint is >
- `prob_constraint_greater_equal`: [0<=float<=1] probability that, if a comparable constraint is selected, that constraint is >=
- `prob_constraint_less`: [0<=float<=1] probability that, if a comparable constraint is selected, that constraint is <
- `prob_constraint_less_equal`: [0<=float<=1] probability that ,if a comparable constraint is selected, that constraint is <=

### Components probabilities
- `prob_property_component`: [0<=float<=1] probability that a property has a component instead of the full value. For example, for a DATE property, the probability that it has date.year instead of just date.

### Components probabilities: DATE
The following group of parameters specifies probabilities that are considered relative to one another, so they should sum to 1.
- `prob_prop_component_date_year`: [0<=float<=1] probability that for the component property of a property of type DATE the year is chosen
- `prob_prop_component_date_month`: [0<=float<=1] probability that for the component property of a property of type DATE the month is chosen
- `prob_prop_component_date_day`: [0<=float<=1] probability that for the component property of a property of type DATE the day is chosen


### Components probabilities: TIME
The following group of parameters specifies probabilities that are considered relative to one another, so they should sum to 1.
- `prob_prop_component_time_hour`: [0<=float<=1] probability that for the component property of a property of type TIME the hour is chosen
- `prob_prop_component_time_minute`: [0<=float<=1] probability that for the component property of a property of type TIME the minute is chosen
- `prob_prop_component_time_second`: [0<=float<=1] probability that for the component property of a property of type TIME the second is chosen
- `prob_prop_component_time_microsecond`: [0<=float<=1] probability that for the component property of a property of type TIME the microsecond is chosen

### Components probabilities: DATETIME
The following group of parameters specifies probabilities that are considered relative to one another, so they should sum to 1.
- `prob_prop_component_datetime_year`: [0<=float<=1] probability that for the component property of a property of type DATETIME the year is chosen
- `prob_prop_component_datetime_month`: [0<=float<=1] probability that for the component property of a property of type DATETIME the month is chosen
- `prob_prop_component_datetime_day`: [0<=float<=1] probability that for the component property of a property of type DATETIME the day is chosen
- `prob_prop_component_datetime_hour`: [0<=float<=1] probability that for the component property of a property of type DATETIME the hour is chosen
- `prob_prop_component_datetime_minute`: [0<=float<=1] probability that for the component property of a property of type DATETIME the minute is chosen
- `prob_prop_component_datetime_second`: [0<=float<=1] probability that for the component property of a property of type DATETIME the second is chosen
- `prob_prop_component_datetime_date`: [0<=float<=1] probability that for the component property of a property of type DATETIME, date is chosen, meaning the datetime is truncated to include only year month day.

### Components probabilities: LOCALDATETIME
The following group of parameters specifies probabilities that are considered relative to one another, so they should sum to 1.
- `prob_prop_component_localdatetime_year`: [0<=float<=1] probability that for the component property of a property of type LOCALDATETIME the year is chosen
- `prob_prop_component_localdatetime_month`: [0<=float<=1] probability that for the component property of a property of type LOCALDATETIME the month is chosen
- `prob_prop_component_localdatetime_day`: [0<=float<=1] probability that for the component property of a property of type LOCALDATETIME the day is chosen
- `prob_prop_component_localdatetime_hour`: [0<=float<=1] probability that for the component property of a property of type LOCALDATETIME the hour is chosen
- `prob_prop_component_localdatetime_minute`: [0<=float<=1] probability that for the component property of a property of type LOCALDATETIME the minute is chosen
- `prob_prop_component_localdatetime_second`: [0<=float<=1] probability that for the component property of a property of type LOCALDATETIME the second is chosen

### Components probabilities: POINT
The following group of parameters specifies probabilities that are considered relative to one another, so they should sum to 1.
- `prob_prop_component_point_x`: [0<=float<=1] probability that for the component property of a property of type POINT the x is chosen
- `prob_prop_component_point_y`: [0<=float<=1] probability that for the component property of a property of type POINT the y is chosen
- `prob_prop_component_point_z`: [0<=float<=1] probability that for the component property of a property of type POINT the z is chosen
