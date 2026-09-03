# Config Parameter Descriptions

### queries to generate
- `num_query_patterns`: Number of queries to try and generate
- `max_query_retries`: number of retries for a given query to try and generate
- `max_nodes_per_graph`: maximum number of nodes in a single graph pattern. Maximum is 8, more than that the program might not finish
- `min_nodes_per_graph`: minimum number of nodes in a single graph pattern. Must  be >= 1 and <= max_nodes_per_graph
- `prob_generating_single_query`: probability of attempting to generate a single query
- `prob_generating_comparison_query`: probability of attempting to generate a comparison query
- `prob_generating_union_query`: probability of attempting to generate a union query
- `prob_generating_call_sub_query`: probability of attempting to generate a call sub query
- `prob_generating_yesno_query`: probability of attempting to generate a yes/no query

- `force_class`: a list of classes, at least one of it or one of force_relation will be included in each query. null otherwise
- `force_relation`: a list of relations, at least one of it or one of force_class will be included in each query. null otherwise

- `prob_aggregator_node`: probability of having an aggregator node in a query
- `prob_aggregator_relation`: probability that if there is an aggregator this gets put on a relation
- `prob_aggregator_sum`: probability that an aggregator be of type sum
- `prob_aggregator_avg`: probability that an aggregator be of type avg
- `prob_aggregator_count`: probability that an aggregator be of type count
- `prob_aggregator_max`: probability that an aggregator be of type max
- `prob_aggregator_min`: probability that an aggregator be of type min

- `prob_count_aggregator_has_property`: probability that the count aggregator is on a property of a node instead of the whole node
- `aggregator_node_max_num`: Maximum amount of aggregators on nodes for a query
- `prob_aggregator_node_multiple`: probability that if there is an aggregator on a query there are more than one
- `prob_nested_aggregator`: probability that if there is an aggregator on a node this is a nested aggregator
- `prob_nested_order_aggr_no_constraint`: probability that if there is a nested aggregator with max or min being the outer, there is no constraint on inner aggregator, e.g.g sum > X order by sum

- `prob_loop_relation`: probability of having a looping relation, right now only on single query
- `prob_hop_relation`: probability of a single query having an hop relation (e.g. -[*2..4]-)
- `hop_relation_min_limit`: minimum 2. highest possible minimum hop in a hop relation
- `prob_hop_relation_has_max`: probability that a hop relation has a maximum so it is [*2..4] instead of [*2]
- `hop_relation_max_limit`: minimum 3. highest possible maximum hop in a hop relation
- `prob_hop_relation_has_name`: probability that a hop relation maintain the relation name, e.g. [:KNOWS*2..4]
- `hop_relation_max_query_nodes`: number of maximum nodes in single queries that allows hop relation. A query with more than hop_relation_max_query_nodes nodes will not have hop relations

- `comparison_query_operation_prob`: prob that comparison query returns the operation comparison, e.g difference, sum, >/</= true/false
- `comparison_query_max_subgraphs`: maximum number of subgraphs present in a comparison query, minimum 2
- `union_query_max_subgraphs`: maximum number of subgraphs present in an union query, minimum 2
- `callsub_query_max_passed_nodes`: maximum number of nodes passed from external query to internal, minimum 1
- `callsub_query_sub_prob_aggregator_node`: probability that the sub query of a subcall query has an aggregator on a node
- `yesno_query_has_condition_prob`: probability that a yesno query attempts to put a condition such as age > 30

### schema
- `use_schema_field_string_matchable`: True/False. If true string matchable constraints are only applied to properties where the schema specifies it, if false they can be applied to any STRING property.
- `use_schema_field_is_orderable`: True/False. If true, min/max aggregators are only applied to properties where the schema specifies it, if false they can be applied to any compatible datatype property.
- `use_schema_field_is_averageable`: True/False. If true, avg aggregators are only applied to properties where the schema specifies it, if false they can be applied to any compatible datatype property.
- `use_schema_field_is_summable`: True/False. If true, sum aggregators are only applied to properties where the schema specifies it, if false they can be applied to any compatible datatype property.
- `use_schema_field_relation_is_countable`: True/False. If true relations answers count aggregators are only applied to relations where the schema specifies it with the is_countable field as true. If false they compatible to any relation.


### grounder options
- `grounder_max_iterations`: Grounder internal number of max iteration per graph to try and ground.
- `grounder_max_res_iterations`: Grounder how many different results set to try for grounding for iteration.


### nodes and relation options
- `relations_max_same_type`: maximum number of relations of the same type in a graph pattern.
- `relations_max_same_type_parallel`: maximum number of relations of the same type parallels coming out of same node.
- `relations_max_query_stacked`: maximum amount of stacked relations in a query
- `relations_max_relation_stacked`: maximum amount of relations in a stacked relation
- `prob_relation_stacked`: probability that a relation has stacked relations
- `prob_relation_stacked_any`: probability that a stacked relation is any (-[]-) instead ot stacked rels (-[:A|B|C]-)
- `nodes_max_same_type`: maximum number of nodes of the same type in a graph pattern.
- `nodes_max_with_constraints`: maximum number of nodes in a pattern with instantiated properties
- `nodes_edge_max_without_constraints`: maximum number of edge nodes without an instantiated property
- `nodes_max_constraints_single_node`: maximum number of instantiated properties on a single node
- `prob_node_multiple_constraints`: probability of having more than one instantiated property in a node with instantiated properties
- `prob_node_or_disjunction_constraint`: probability that a node with multiple constrains as the OR disjunction
- `prob_comparable_constraint`: probability that if an instantiated property supports a comparable constraint (<,>,<=,>=), then a comparable constrain is chosen instead of equal (=)
- `prob_string_matchable_constraint`: probability that if an instantiated property supports a string matching constraint (START WITH, ENDS WITH, CONTAINS), then a string matching constrain is chosen instead of equal (=)
- `prob_constraint_negation`: probability that an instantiated property has the NOT negation constraint
- `prob_is_nullable_constraint`: probability that a property that supports it has the IS NULL or IS NOT NULL constraint
- `answers_max_number`: maximum number of returned answers per pattern
- `prob_answer_return_property`: probability of an answer node having a property associated (RETURN x.property)
- `prob_answer_be_aggregator`: probability of an answer having an aggregator (e.g. RETURN SUM(x.prop))
- `prob_answer_be_nested_aggregator`: probability of an answer being a nested aggregator answer
- `prob_answer_be_relation`: probability of an answer being a relation
- `prob_answer_rel_be_aggregator`: probability of a relation answer having an aggregator (e.g. RETURN SUM(r.prop))
- `prob_answer_rel_be_nested_aggregator`: probability of a relation answer being a nested aggregator answer
- `prob_answer_count_aggr_property`: probability that a returned answer with a count aggregator has a property (e.g. RETURN COUNT(DISTINCT x0.property) instead of RETURN COUNT(DISTINCT x0)
- `prob_answer_return_node_aggregator`: probability that if a node has an aggregator this gets added to the returned answers
- `prob_group_by_prop_answer`: probability of grouping by an answer property if conditions admit it
- `prob_limit_answer`: probability that the queries has limit return
- `limit_answer_max`: maximum value of the limit return in query
- `avoid_mix_whole_prop_answers`: True/False. If True it does not allow returning a whole node and also a property of it (e.g. RETURN x0, x0.age)
- `avoid_return_aggregator_same_node`: True/False. If True it does not allow returning a node (or a node property) and an aggregator on the same node (e.g RETURN x0, MIN(x0.age), however it allows RETURN x0, MIN(x1.age))
- `identifier_properties_only_in_edge_nodes`: True/False is_identifier properties can only be grounded on edge nodes
- `no_identifier_property_in_answer_node`: True/False identifier property is not instantiated if node (or a property of its) is returned as an answer
- `scale_comparable_constraints`: True/False, if a property is instantiated with a comparable constraint, meaning for example prop > 3123.29  or prop < 1978, then instead of keeping the value of the node we scale it up or down, in the example something like prop > 3100  and prop < 1985. The possible properties affected would be those with numbers, dates and times
- `scale_number_max_percentage`: (value from 1 to 100) If scale_comparable_constraints is True, when scaling the value of a property of type intger or float, we will scale at maximum to a number which difference is scale_number_max_percentage of the value
- `scale_date_max_days_offset`: (minimum 1) If scale_comparable_constraints is True, when scaling the value of a property of type date, datetime or localdatetime, we will scale it at maximum scale_date_max_days_offset days from the date. 
- `scale_float_smart_round`: True/False. If scale_comparable_constraints is True, when scaling the value of a property of type float, we will try to round it smartly. e.g. if the original value is 3432.000 and we scale it to 3429.32121431
we round it to 3429.0
- `grounder_datetime_reset_time`: True/False. If scale_comparable_constraints is True, when scaling the value of a property of type datetime or localdatetime we set hours, minute, seconds to zero
- `prob_count_optional_match`: Probability to use optional match if there is an edge node that has a count answer on it and there are no other answers with aggregators in the query and there is at least another answer
- `prob_answer_aggr_is_sum`: Probability that if an answer has an aggregator this is of type sum.
- `prob_answer_aggr_is_avg`: Probability that if an answer has an aggregator this is of type avg.
- `prob_answer_aggr_is_count`: Probability that if an answer has an aggregator this is of type count.
- `prob_answer_aggr_is_max`: Probability that if an answer has an aggregator this is of type max.
- `prob_answer_aggr_is_min`: Probability that if an answer has an aggregator this is of type min. 
- `prob_answer_rel_aggr_is_sum`: Probability that if a relation answer has an aggregator this is of type sum.
- `prob_answer_rel_aggr_is_avg`: Probability that if a relation answer has an aggregator this is of type avg.
- `prob_answer_rel_aggr_is_count`: Probability that if a relation answer has an aggregator this is of type count.
- `prob_answer_rel_aggr_is_max`: Probability that if a relation answer has an aggregator this is of type max.
- `prob_answer_rel_aggr_is_min`: Probability that if a relation answer has an aggregator this is of type min. 
- `aggr_max_min_top_n`: True or False. Allow queries with a max or min aggregator to ask for the top N instead of the maximum or minimum. This only trigger if there is no answer that has the max, min or count aggregator, otherwise the query makes no sense.
- `aggr_max_min_top_n_prob`: if aggr_max_min_top_n is True, probability that top N is chosen instead of top 1
- `aggr_max_min_top_n_max`: minimum 2. if aggr_max_min_top_n is True, max value of top N, for example if 5 at max the first 5
- `aggr_max_min_top_n_infinite_prob`: if we decide that aggr should be top n, then probability that instead of topn it is just ordering (infinite n)
- `prob_relation_constraint`: probability to instantiate a property constraint for a relation in a query
- `relations_max_with_constraints`: maximum number of relations in a pattern with instantiated properties
- `relations_max_constraints_single_relation`: maximum number of instantiated properties on a single relations
- `prob_relation_multiple_constraints`: probability of having more than one instantiated property in a relation with instantiated properties

### neo4j options
- `neo4j_transaction_timeout`: neo4j transaction timeout limit

### property constraints string matching
- `prob_constraint_contains`: probability that the string matching constraint CONTAINS is choses in case such constraint is chosen. If the string is made up only of one word (as per whitespace divider) the CONTAINS constraint won't be applied
- `prob_constraint_starts_with`: probability that the string matching constraint STARTS WITH is choses in case such constraint is chosen.
- `prob_constraint_ends_with`: probability that the string matching constraint ENDS WITH is choses in case such constraint is chosen.
- `prob_constraint_starts_with_full_word`: probability that if STARTS WITH constraint is selected the value will be a full word instead of letters
- `prob_constraint_ends_with_full_word`: probability that if ENDS WITH constraint is selected the value will be a full word instead of letters
### property constraints comparable
- `prob_constraint_greater`: probability that if a comparable constraint is selected that constraint is >
- `prob_constraint_greater_equal`: probability that if a comparable constraint is selected that constraint is >=
- `prob_constraint_less`: probability that if a comparable constraint is selected that constraint is <
- `prob_constraint_less_equal`: probability that if a comparable constraint is selected that constraint is <=

### components prob: DATE
- `prob_property_component`: probability that a property has a component instead of the full value. For example a DATE property probability that it has date.year instead of just date
### components prob: DATE
- `prob_prop_component_date_year`: probability that for the component property of a property of type DATE the year is chosen
- `prob_prop_component_date_month`: probability that for the component property of a property of type DATE the month is chosen
- `prob_prop_component_date_day`: probability that for the component property of a property of type DATE the day is chosen
### components prob: TIME
- `prob_prop_component_time_hour`: probability that for the component property of a property of type TIME the hour is chosen
- `prob_prop_component_time_minute`: probability that for the component property of a property of type TIME the minute is chosen
- `prob_prop_component_time_second`: probability that for the component property of a property of type TIME the second is chosen
- `prob_prop_component_time_microsecond`: probability that for the component property of a property of type TIME the microsecond is chosen
### components prob: DATETIME
- `prob_prop_component_datetime_year`: probability that for the component property of a property of type DATETIME the year is chosen
- `prob_prop_component_datetime_month`: probability that for the component property of a property of type DATETIME the month is chosen
- `prob_prop_component_datetime_day`: probability that for the component property of a property of type DATETIME the day is chosen
- `prob_prop_component_datetime_hour`: probability that for the component property of a property of type DATETIME the hour is chosen
- `prob_prop_component_datetime_minute`: probability that for the component property of a property of type DATETIME the minute is chosen
- `prob_prop_component_datetime_second`: probability that for the component property of a property of type DATETIME the second is chosen
- `prob_prop_component_datetime_date`: probability that for the component property of a property of type DATETIME, date is chosen, meaning the datetime is truncated to include only year month day.
### components prob: LOCALDATETIME
- `prob_prop_component_localdatetime_year`: probability that for the component property of a property of type LOCALDATETIME the year is chosen
- `prob_prop_component_localdatetime_month`: probability that for the component property of a property of type LOCALDATETIME the month is chosen
- `prob_prop_component_localdatetime_day`: probability that for the component property of a property of type LOCALDATETIME the day is chosen
- `prob_prop_component_localdatetime_hour`: probability that for the component property of a property of type LOCALDATETIME the hour is chosen
- `prob_prop_component_localdatetime_minute`: probability that for the component property of a property of type LOCALDATETIME the minute is chosen
- `prob_prop_component_localdatetime_second`: probability that for the component property of a property of type LOCALDATETIME the second is chosen
### components prob: POINT
- `prob_prop_component_point_x`:probability that for the component property of a property of type POINT the x is chosen
- `prob_prop_component_point_y`:probability that for the component property of a property of type POINT the y is chosen
- `prob_prop_component_point_z`:probability that for the component property of a property of type POINT the z is chosen
