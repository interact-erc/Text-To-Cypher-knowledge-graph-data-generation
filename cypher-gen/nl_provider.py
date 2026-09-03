import json


class BaseCypherNLProvider:

    CLASS_TO_PROPERTIES = "with"
    RELATION_CLASS_TO_PROPERTIES = "- with"
    RELATION_PROPERTIES_TO_EXIT = "-"
    PROPERTY_TO_CONSTRAINT = "that is"
    PROPERTY_TO_CONSTRAINT_NEGATION = "not"
    PROPERTY_CONJUNCTION = "and"
    PROPERTY_OR_DISJUNCTION = "or"
    PROTO_NL_NLS_CONJUNCTION = "that \n-"  # "\nAND also"
    PROTO_NL_NLS_CONJUNCTION_CHAINS = "\n-"
    PROTO_NL_NLS_SAME_NODE_INNER_CONJUNCTION = "and that"
    PROTO_NL_TO_UNCONSTRAINED_NODE = "any"
    PROTO_NL_PROPERTY_AGGREGATOR_CONJUNCTION = " and with "
    PROTO_NL_SECOND_CHAIN_REL_INTRO = "should"
    PROTO_NL_REL_INTRO = "that"
    TARGET_SUBREF_NL = "the target"
    COMMA = ","
    OPEN_PARENTHESIS = "("
    CLOSED_PARENTHESIS = ")"
    PROTO_NL_MLIC = "the one"
    PROTO_NL_MLIC_CONJUNCTION = "and"
    LOOP_RELATION_INTRO = "and both"
    OPTIONAL_MATCH_INTRO = ", and list the count of"
    OPTIONAL_MATCH_INTRO_2 = "for each of those that"
    STACKED_MULTI_REL_EMPTY_SNIPPET = "have any involvement or relation with"
    STACKED_MULTI_REL_CONJUNCTION = "or"
    HOP_RELATION_INTRO = "with path length"
    HOP_RELATION_OUTRO = "hops to"
    HOP_RELATION_TO_MAX_HOP = "to"
    LIMIT_INTRO = "limiting the results by"

    AGG_COUNT = "the count of"
    AGG_AVG = "the average"
    AGG_SUM = "the sum of"
    AGG_MAX = "the maximum"
    AGG_MIN = "the minimum"
    AGG_TOP_N = "the top"
    AGG_TOP_N_MAX = "maximum"
    AGG_TOP_N_MIN = "minimum"
    AGG_TOP_N_INFINITE = "ordered by the"
    AGG_COUNT_MIDDLE_NODE_PROP = "total distinct"

    AGG_NESTED_CONJUNCTION = "of"

    CONSTR_G = "greater than"
    CONSTR_L = "less than"
    CONSTR_GE = "greater or equal than"
    CONSTR_LE = "less or equal than"
    CONSTR_E = ""  # "equal to"
    CONSTR_SW = "starts with"
    CONSTR_EW = "ends with"
    CONSTR_C = "contains"
    CONSTR_STRING_MATCH_ENCLOSING = "'"
    CONSTR_IS_NULL = "null"
    CONSTR_IS_NOT_NULL = "not null"

    QUESTION_GENERAL = "list"
    QUESTION_INTRO_GROUPED = "grouped by"
    QUESTION_COUNT = "how many"
    QUESTION_AVG = "what is the average"
    QUESTION_SUM = "what is the sum of"
    QUESTION_MAX = "what is the maximum"
    QUESTION_MIN = "what is the minimum"
    QUESTION_SUM_COUNT = "what is the total number of"
    QUESTION_AVG_COUNT = "what is the average number of"
    QUESTION_MIN_COUNT = "what is the minimum number of"
    QUESTION_MIN_AVG = "what is the minimum of the average of"
    QUESTION_MIN_SUM = "what is the minimum of the sum of"
    QUESTION_MAX_COUNT = "what is the maximum number of"
    QUESTION_MAX_AVG = "what is the maximum of the average of"
    QUESTION_MAX_SUM = "what is the maximum of the sum of"
    QUESTION_CONJUNCTION = "and"
    QUESTION_TO_NODE = "of"
    QUESTION_END_CONJUNCTION = "each"
    QUESTION_END_CONJUNCTION_WITH_LIMIT = ""
    QUESTION_COUNT_AGGR_PROP_BEFORE = "distinct"
    QUESTION_COUNT_AGGR_PROP_AFTER = "exist"
    QUESTION_COUNT_AGGR_WHOLE_END_CONJUNCTION = ""

    QUESTION_COUNT_SUM_AVG_PER = "per"

    MIDDLE_NODE_QUESTION_INTRO_WITH_LIMIT = "list also"
    MIDDLE_NODE_QUESTION_INTRO = "for each list also"
    MIDDLE_NODE_QUESTION_COUNT = "the count of"
    MIDDLE_NODE_QUESTION_AVG = "the average of"
    MIDDLE_NODE_QUESTION_SUM = "the sum of"
    MIDDLE_NODE_QUESTION_MAX = "the maximum of"
    MIDDLE_NODE_QUESTION_MIN = "the minimum of"
    MIDDLE_NODE_QUESTION_INTRO_TO_PROP = "the"
    MIDDLE_NODE_QUESTION_GROUPED_BY = "grouped by"
    MIDDLE_NODE_QUESTION_CLAUSE_CONJUNCTION = "and"
    MIDDLE_NODE_QUESTION_COUNT_AGGR_PROP_CONJUNCTION = "distinct"

    MIDDLE_NODE_QUESTION_SUM_COUNT = "the total of how many of these"
    MIDDLE_NODE_QUESTION_AVG_COUNT = "the average of how many of these"
    MIDDLE_NODE_QUESTION_MIN_COUNT = "the minimum of how many of these"
    MIDDLE_NODE_QUESTION_MIN_AVG = "the minimum of the average of"
    MIDDLE_NODE_QUESTION_MIN_SUM = "the minimum of the sum of"
    MIDDLE_NODE_QUESTION_MAX_COUNT = "the maximum of how many of these"
    MIDDLE_NODE_QUESTION_MAX_AVG = "the maximum of the average of"
    MIDDLE_NODE_QUESTION_MAX_SUM = "the maximum of the sum of"

    MIDDLE_REL_QUESTION_INTRO_WITH_LIMIT = "list also"
    MIDDLE_REL_QUESTION_INTRO = "for each list also"
    MIDDLE_REL_QUESTION_COUNT = "the count of these"
    MIDDLE_REL_QUESTION_AVG = "the average of"
    MIDDLE_REL_QUESTION_SUM = "the sum of"
    MIDDLE_REL_QUESTION_MAX = "the maximum of"
    MIDDLE_REL_QUESTION_MIN = "the minimum of"
    MIDDLE_REL_QUESTION_INTRO_TO_PROP = "the"
    MIDDLE_REL_QUESTION_GROUPED_BY = "grouped by"
    MIDDLE_REL_QUESTION_CLAUSE_CONJUNCTION = "and"
    MIDDLE_REL_QUESTION_COUNT_AGGR_PROP_CONJUNCTION = "distinct"
    MIDDLE_REL_QUESTION_COUNT_CLOSURE = "action"

    MIDDLE_REL_QUESTION_SUM_COUNT = "the total of how many of these"
    MIDDLE_REL_QUESTION_AVG_COUNT = "the average of how many of these"
    MIDDLE_REL_QUESTION_MIN_COUNT = "the minimum of how many of these"
    MIDDLE_REL_QUESTION_MIN_AVG = "the minimum of the average of"
    MIDDLE_REL_QUESTION_MIN_SUM = "the minimum of the sum of"
    MIDDLE_REL_QUESTION_MAX_COUNT = "the maximum of how many of these"
    MIDDLE_REL_QUESTION_MAX_AVG = "the maximum of the average of"
    MIDDLE_REL_QUESTION_MAX_SUM = "the maximum of the sum of"

    UNION_QUERY_QUESTION_CONJUNCTION = "and"
    UNION_QUERY_EITHER_NODES = "that are either\n"
    UNION_QUERY_OR_NODES = "\nOR\n"

    COMPARISON_QUERY_QUESTION_INTRODUCTION = "list"
    COMPARISON_QUERY_TO_NODE = "the"
    COMPARISON_QUERY_TO_PROP = "of"
    COMPARISON_QUERY_OPER_MAX = "is bigger than"
    COMPARISON_QUERY_OPER_MIN = "is smaller than"
    COMPARISON_QUERY_QUERIES_INTRO = "Among the\n"
    COMPARISON_QUERY_QUERY_LIST_SYMBOL = ")"
    COMPARISON_QUERY_QUERY_END = "\n"
    COMPARISON_QUERY_DISAMB_OPEN_PARENTHESIS = "("
    COMPARISON_QUERY_DISAMB_CLOSED_PARENTHESIS = ")"
    COMPARISON_QUERY_OTHERWISE_CONNECTOR = ", otherwise"
    COMPARISON_QUERY_IF_PROP_CONDITION = "if the"
    COMPARISON_QUERY_PROP_CONDITION_CONJUNCTION = "and"
    COMPARISON_QUERY_RE_OPER_INTRO_SUM = "What is the sum between the"
    COMPARISON_QUERY_RE_OPER_INTRO_MINUS = "What is the difference between the"
    COMPARISON_QUERY_RE_OPER_INTRO_COMP = "Is the"
    COMPARISON_QUERY_RE_OPER_MIDDLE_SUM = "and the"
    COMPARISON_QUERY_RE_OPER_MIDDLE_MINUS = "and the"
    COMPARISON_QUERY_RE_OPER_MIDDLE_G = "greater than the"
    COMPARISON_QUERY_RE_OPER_MIDDLE_L = "less than the"
    COMPARISON_QUERY_RE_OPER_MIDDLE_E = "equal to the"

    CALLSUB_QUERY_INTRO_CALL = "\nand list"
    CALLSUB_QUERY_INTRO_ENTITY_POINTER = "for each of that"
    CALLSUB_QUERY_ENTITY_POINTER = "that"
    CALLSUB_QUERY_ENTITY_POINTER_WITH_SYMBOLS = "$$%#@that"
    CALLSUB_QUERY_POINTER_CONJUNCTION = "and"
    CALLSUB_QUERY_INTRO_TO_SUBQUERY = ":\n"

    YESNO_QUERY_EXIST_QUESTION = "Does exist"
    YESNO_QUERY_EXIST_QUESTION_IDENT = "Does"
    YESNO_QUERY_QUESTION_MARK = "?"
    YESNO_QUERY_COND_QUESTION = "Is the"
    YESNO_QUERY_COND_TO_CLASS = "for"

    COMPONENT_TO_PROPERTY = "of"
    COMPONENT_PROPERTY_NL_YEAR = "year"
    COMPONENT_PROPERTY_NL_MONTH = "month"
    COMPONENT_PROPERTY_NL_DAY = "day"
    COMPONENT_PROPERTY_NL_HOUR = "hour"
    COMPONENT_PROPERTY_NL_MINUTE = "minute"
    COMPONENT_PROPERTY_NL_SECOND = "second"
    COMPONENT_PROPERTY_NL_MICROSECOND = "microsecond"
    COMPONENT_PROPERTY_NL_X = "longitude"
    COMPONENT_PROPERTY_NL_Y = "latitude"
    COMPONENT_PROPERTY_NL_Z = "altitude"
    COMPONENT_PROPERTY_NL_YEARS = "years"
    COMPONENT_PROPERTY_NL_MONTHS = "months"
    COMPONENT_PROPERTY_NL_DAYS = "days"
    COMPONENT_PROPERTY_NL_HOURS = "hours"
    COMPONENT_PROPERTY_NL_MINUTES = "minutes"
    COMPONENT_PROPERTY_NL_SECONDS = "seconds"
    COMPONENT_PROPERTY_NL_MICROSECONDS = "microseconds"
    COMPONENT_VALUE_NL_DAY1 = "st"
    COMPONENT_VALUE_NL_DAY2 = "nd"
    COMPONENT_VALUE_NL_DAY3 = "rd"
    COMPONENT_VALUE_NL_DAY4 = "th"
    COMPONENT_VALUE_NL_MONTH1 = "january"
    COMPONENT_VALUE_NL_MONTH2 = "february"
    COMPONENT_VALUE_NL_MONTH3 = "march"
    COMPONENT_VALUE_NL_MONTH4 = "april"
    COMPONENT_VALUE_NL_MONTH5 = "may"
    COMPONENT_VALUE_NL_MONTH6 = "june"
    COMPONENT_VALUE_NL_MONTH7 = "july"
    COMPONENT_VALUE_NL_MONTH8 = "august"
    COMPONENT_VALUE_NL_MONTH9 = "september"
    COMPONENT_VALUE_NL_MONTH10 = "october"
    COMPONENT_VALUE_NL_MONTH11 = "november"
    COMPONENT_VALUE_NL_MONTH12 = "december"

    def __init__(self):
        self.classes = None
        self.relations = None

    def get_node_class_nl(self, node_class):
        return node_class

    def get_relation_class_nl(self, relation_class, domain, range, from_domain):
        if from_domain:
            return relation_class
        return f"INVERSE({relation_class})"

    def get_property_nl(self, property, node):
        return property

    def get_relation_property_nl(self, property, relation):
        return property

    def get_value_nl(self, value):
        return value

    def is_name_property(self, node_class, property_name):
        return False

    def get_aggregator_snippet(self, name, limit_number):
        if name == "COUNT":
            return self.AGG_COUNT
        elif name == "AVG":
            return self.AGG_AVG
        elif name == "SUM":
            return self.AGG_SUM
        elif name == "MAX":
            if limit_number:
                if limit_number == -1:
                    return f"{self.AGG_TOP_N_INFINITE} {self.AGG_TOP_N_MAX}"
                return f"{self.AGG_TOP_N} {limit_number} {self.AGG_TOP_N_MAX}"
            return self.AGG_MAX
        elif name == "MIN":
            if limit_number:
                if limit_number == -1:
                    return f"{self.AGG_TOP_N_INFINITE} {self.AGG_TOP_N_MIN}"
                return f"{self.AGG_TOP_N} {limit_number} {self.AGG_TOP_N_MIN}"
            return self.AGG_MIN
        else:
            raise ValueError(f"Unknown aggregator: {name}")

    def get_constraint_snippet(self, constraint):
        if constraint == ">":
            return self.CONSTR_G
        elif constraint == ">=":
            return self.CONSTR_GE
        elif constraint == "<":
            return self.CONSTR_L
        elif constraint == "<=":
            return self.CONSTR_LE
        elif constraint == "=":
            return self.CONSTR_E
        elif constraint == "STARTS WITH":
            return self.CONSTR_SW
        elif constraint == "ENDS WITH":
            return self.CONSTR_EW
        elif constraint == "CONTAINS":
            return self.CONSTR_C
        else:
            raise ValueError(f"Unknown constraint: {constraint}")

    def get_opening_question_snippet(self, aggregator):
        if aggregator == "COUNT":
            return self.QUESTION_COUNT
        elif aggregator == "AVG":
            return self.QUESTION_AVG
        elif aggregator == "SUM":
            return self.QUESTION_SUM
        elif aggregator == "MAX":
            return self.QUESTION_MAX
        elif aggregator == "MIN":
            return self.QUESTION_MIN
        else:
            raise ValueError(f"Unknown aggregator: {aggregator}")

    def get_opening_question_snippet_nested_aggr(self, outer_aggr, aggr):
        if outer_aggr == "SUM" and aggr == "COUNT":
            return self.QUESTION_SUM_COUNT
        elif outer_aggr == "AVG" and aggr == "COUNT":
            return self.QUESTION_AVG_COUNT
        elif outer_aggr == "MIN" and aggr == "COUNT":
            return self.QUESTION_MIN_COUNT
        elif outer_aggr == "MIN" and aggr == "AVG":
            return self.QUESTION_MIN_AVG
        elif outer_aggr == "MIN" and aggr == "SUM":
            return self.QUESTION_MIN_SUM
        elif outer_aggr == "MAX" and aggr == "COUNT":
            return self.QUESTION_MAX_COUNT
        elif outer_aggr == "MAX" and aggr == "AVG":
            return self.QUESTION_MAX_AVG
        elif outer_aggr == "MAX" and aggr == "SUM":
            return self.QUESTION_MAX_SUM
        else:
            raise ValueError(f"Unknown nested aggregator: {outer_aggr} of {aggr}")

    def get_middle_node_question_outer_aggregator_snippet(self, outer_aggr, aggr):
        if outer_aggr == "SUM" and aggr == "COUNT":
            return self.MIDDLE_NODE_QUESTION_SUM_COUNT
        elif outer_aggr == "AVG" and aggr == "COUNT":
            return self.MIDDLE_NODE_QUESTION_AVG_COUNT
        elif outer_aggr == "MIN" and aggr == "COUNT":
            return self.MIDDLE_NODE_QUESTION_MIN_COUNT
        elif outer_aggr == "MIN" and aggr == "AVG":
            return self.MIDDLE_NODE_QUESTION_MIN_AVG
        elif outer_aggr == "MIN" and aggr == "SUM":
            return self.MIDDLE_NODE_QUESTION_MIN_SUM
        elif outer_aggr == "MAX" and aggr == "COUNT":
            return self.MIDDLE_NODE_QUESTION_MAX_COUNT
        elif outer_aggr == "MAX" and aggr == "AVG":
            return self.MIDDLE_NODE_QUESTION_MAX_AVG
        elif outer_aggr == "MAX" and aggr == "SUM":
            return self.MIDDLE_NODE_QUESTION_MAX_SUM
        else:
            raise ValueError(f"Unknown nested aggregator: {outer_aggr} of {aggr}")

    def get_middle_node_question_aggregator_snippet(self, aggregator):
        if aggregator == "COUNT":
            return self.MIDDLE_NODE_QUESTION_COUNT
        elif aggregator == "AVG":
            return self.MIDDLE_NODE_QUESTION_AVG
        elif aggregator == "SUM":
            return self.MIDDLE_NODE_QUESTION_SUM
        elif aggregator == "MAX":
            return self.MIDDLE_NODE_QUESTION_MAX
        elif aggregator == "MIN":
            return self.MIDDLE_NODE_QUESTION_MIN
        else:
            raise ValueError(f"Unknown aggregator: {aggregator}")

    def get_middle_rel_question_outer_aggregator_snippet(self, outer_aggr, aggr):
        if outer_aggr == "SUM" and aggr == "COUNT":
            return self.MIDDLE_REL_QUESTION_SUM_COUNT
        elif outer_aggr == "AVG" and aggr == "COUNT":
            return self.MIDDLE_REL_QUESTION_AVG_COUNT
        elif outer_aggr == "MIN" and aggr == "COUNT":
            return self.MIDDLE_REL_QUESTION_MIN_COUNT
        elif outer_aggr == "MIN" and aggr == "AVG":
            return self.MIDDLE_REL_QUESTION_MIN_AVG
        elif outer_aggr == "MIN" and aggr == "SUM":
            return self.MIDDLE_REL_QUESTION_MIN_SUM
        elif outer_aggr == "MAX" and aggr == "COUNT":
            return self.MIDDLE_REL_QUESTION_MAX_COUNT
        elif outer_aggr == "MAX" and aggr == "AVG":
            return self.MIDDLE_REL_QUESTION_MAX_AVG
        elif outer_aggr == "MAX" and aggr == "SUM":
            return self.MIDDLE_REL_QUESTION_MAX_SUM
        else:
            raise ValueError(f"Unknown nested aggregator: {outer_aggr} of {aggr}")

    def get_middle_rel_question_aggregator_snippet(self, aggregator):
        if aggregator == "COUNT":
            return self.MIDDLE_REL_QUESTION_COUNT
        elif aggregator == "AVG":
            return self.MIDDLE_REL_QUESTION_AVG
        elif aggregator == "SUM":
            return self.MIDDLE_REL_QUESTION_SUM
        elif aggregator == "MAX":
            return self.MIDDLE_REL_QUESTION_MAX
        elif aggregator == "MIN":
            return self.MIDDLE_REL_QUESTION_MIN
        else:
            raise ValueError(f"Unknown aggregator: {aggregator}")

    def get_comparison_return_operation_question_intro(self, operator):
        if operator == "+":
            return self.COMPARISON_QUERY_RE_OPER_INTRO_SUM
        elif operator == "-":
            return self.COMPARISON_QUERY_RE_OPER_INTRO_MINUS
        if operator in ("<", ">", "="):
            return self.COMPARISON_QUERY_RE_OPER_INTRO_COMP
        else:
            raise ValueError(f"Unknown operator: {operator}")

    def get_comparison_return_operation_question_middle(self, operator):
        if operator == "+":
            return self.COMPARISON_QUERY_RE_OPER_MIDDLE_SUM
        elif operator == "-":
            return self.COMPARISON_QUERY_RE_OPER_MIDDLE_MINUS
        if operator == ">":
            return self.COMPARISON_QUERY_RE_OPER_MIDDLE_G
        if operator == "<":
            return self.COMPARISON_QUERY_RE_OPER_MIDDLE_L
        if operator == "=":
            return self.COMPARISON_QUERY_RE_OPER_MIDDLE_E
        else:
            raise ValueError(f"Unknown operator: {operator}")

    def get_component_nl(self, component):
        if component == "year":
            return self.COMPONENT_PROPERTY_NL_YEAR
        elif component == "month":
            return self.COMPONENT_PROPERTY_NL_MONTH
        elif component == "day":
            return self.COMPONENT_PROPERTY_NL_DAY
        elif component == "hour":
            return self.COMPONENT_PROPERTY_NL_HOUR
        elif component == "minute":
            return self.COMPONENT_PROPERTY_NL_MINUTE
        elif component == "second":
            return self.COMPONENT_PROPERTY_NL_SECOND
        elif component == "microsecond":
            return self.COMPONENT_PROPERTY_NL_MICROSECOND
        elif component == "x":
            return self.COMPONENT_PROPERTY_NL_X
        elif component == "y":
            return self.COMPONENT_PROPERTY_NL_Y
        elif component == "z":
            return self.COMPONENT_PROPERTY_NL_Z
        elif component == "years":
            return self.COMPONENT_PROPERTY_NL_YEARS
        elif component == "months":
            return self.COMPONENT_PROPERTY_NL_MONTHS
        elif component == "days":
            return self.COMPONENT_PROPERTY_NL_DAYS
        elif component == "hours":
            return self.COMPONENT_PROPERTY_NL_HOURS
        elif component == "minutes":
            return self.COMPONENT_PROPERTY_NL_MINUTES
        elif component == "seconds":
            return self.COMPONENT_PROPERTY_NL_SECONDS
        elif component == "microseconds":
            return self.COMPONENT_PROPERTY_NL_MICROSECONDS
        else:
            raise ValueError(f"Unknown property component for proto-nl: {component}")

    def get_component_value_nl(self, value, component):
        if component == "day":
            if value in (1, 21, 31):
                return str(value) + self.COMPONENT_VALUE_NL_DAY1
            elif value in (2, 22):
                return str(value) + self.COMPONENT_VALUE_NL_DAY2
            elif value in (3, 23):
                return str(value) + self.COMPONENT_VALUE_NL_DAY3
            else:
                return str(value) + self.COMPONENT_VALUE_NL_DAY4
        elif component == "month":
            if value == 1:
                return self.COMPONENT_VALUE_NL_MONTH1
            if value == 2:
                return self.COMPONENT_VALUE_NL_MONTH2
            if value == 3:
                return self.COMPONENT_VALUE_NL_MONTH3
            if value == 4:
                return self.COMPONENT_VALUE_NL_MONTH4
            if value == 5:
                return self.COMPONENT_VALUE_NL_MONTH5
            if value == 6:
                return self.COMPONENT_VALUE_NL_MONTH6
            if value == 7:
                return self.COMPONENT_VALUE_NL_MONTH7
            if value == 8:
                return self.COMPONENT_VALUE_NL_MONTH8
            if value == 9:
                return self.COMPONENT_VALUE_NL_MONTH9
            if value == 10:
                return self.COMPONENT_VALUE_NL_MONTH10
            if value == 11:
                return self.COMPONENT_VALUE_NL_MONTH11
            if value == 12:
                return self.COMPONENT_VALUE_NL_MONTH12
        else:
            return value


class JSONSchemaCypherNLProvider(BaseCypherNLProvider):

    def __init__(self, schema_path):
        with open(schema_path, "r") as file:
            data = json.load(file)
        self.classes = data["classes"]
        self.relations = data["relations"]

    def get_node_class_nl(self, node_class):
        if node_class in self.classes:
            return self.classes[node_class]["description"]
        return node_class

    def get_relation_class_nl(self, relation_class, domain, range, from_domain):
        rel_type = next(
            (
                rel
                for rel in self.relations
                if rel.get("label") == relation_class
                and rel.get("domain") == domain
                and rel.get("range") == range
            ),
            None,
        )
        if not rel_type:
            rel_type = next(
                (
                    rel
                    for rel in self.relations
                    if rel.get("label") == relation_class
                    and rel.get("domain") == range
                    and rel.get("range") == domain
                ),
                None,
            )
        if rel_type:
            if from_domain:
                return rel_type["description"]
            return rel_type["reverse_description"]

        if from_domain:
            return relation_class
        return f"INVERSE({relation_class})"

    def get_property_nl(self, property, node):
        if node.name in self.classes:
            if property in self.classes[node.name]["properties"]:
                return self.classes[node.name]["properties"][property]["description"]
        return property

    def get_relation_property_nl(self, property, relation):
        rel_type = next(
            (
                rel
                for rel in self.relations
                if rel.get("label") == relation.name
                and rel.get("domain") == relation.in_node.name
                and rel.get("range") == relation.out_node.name
            ),
            None,
        )
        if not rel_type:
            rel_type = next(
                (
                    rel
                    for rel in self.relations
                    if rel.get("label") == relation.name
                    and rel.get("domain") == relation.out_node.name
                    and rel.get("range") == relation.in_node.name
                ),
                None,
            )

        if rel_type:
            if property in rel_type["properties"]:
                return rel_type["properties"][property]["description"]
        return property

    def is_name_property(self, node_class, property_name):
        if node_class in self.classes:
            if property_name in self.classes[node_class]["properties"]:
                return self.classes[node_class]["properties"][property_name].get(
                    "is_name", False
                )
        return False
