from neo4j import GraphDatabase
from neo4j.exceptions import SessionError

CONSTRAINT_COMPARABLES = ("<", ">", ">=", "<=")
DATATYPES_COMPARABLE = (
    "INTEGER",
    "FLOAT",
    "DATE",
    "DATETIME",
    "LOCALDATETIME",
    "TIME",
    "DURATION",
)
DATATYPES_SUM = ("INTEGER", "FLOAT")
DATATYPES_AVERAGE = ("INTEGER", "FLOAT", "DURATION")
DATATYPES_COUNTABLE = (
    "LIST[STRING]",
    "LIST[INTEGER]",
    "LIST[FLOAT]",
    "LIST[DATE]",
    "LIST[DATETIME]",
    "LIST[LOCALDATETIME]",
    "LIST[TIME]",
)
CONSTRAINT_STRING_MATCHING = ("STARTS WITH", "ENDS WITH", "CONTAINS")
DATATYPES_STRING_MATCHABLE = ("STRING",)

DATATYPES_WITH_COMPONENTS = (
    "DATE",
    "DATETIME",
    "LOCALDATETIME",
    "TIME",
    "DURATION",
    "POINT",
)
VARIABLE_NAMES = (
    "x",
    "y",
    "n",
    "m",
    "p",
    "k",
    "w",
    "a",
    "b",
    "c",
    "d",
    "e",
    "f",
    "g",
    "h",
    "q",
    "s",
    "t",
    "u",
)


class Neo4jConnection:
    def __init__(self, uri, user, password):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
        self.transaction_timeout = 10

    def close(self):
        self.driver.close()

    def query(self, query, parameters=None):
        # TODO insert timeout as a parameter
        with self.driver.session() as session:
            try:
                with session.begin_transaction(timeout=self.transaction_timeout) as tx:
                    result = tx.run(query, parameters)
                    return [record for record in result]
            except SessionError as e:
                return []


def get_entity_value_string(value, datatype):
    if datatype and datatype.startswith("LIST["):
        datatype = datatype[5:-1]
    if datatype == "STRING":
        return f'"{value}"'
    elif datatype == "DATE":
        return f"date('{value}')"
    elif datatype == "TIME":
        return f"time('{value}')"
    elif datatype == "DATETIME":
        return f"datetime('{value}')"
    elif datatype == "LOCALDATETIME":
        return f"localdatetime('{value}')"
    elif datatype == "DURATION":
        return f"duration('{value}')"
    elif datatype == "INTEGER":
        return value
    elif datatype == "FLOAT":
        return value
    elif datatype == "BOOLEAN":
        return value
    elif datatype == "UUID":
        return f'"{value}"'
    elif datatype == "POINT":
        if "longitude" in value:
            if "height" in value:
                return f"point({{longitude:{value['longitude']}, latitude:{value['latitude']}, height:{value['height']}}})"
            return f"point({{longitude:{value['longitude']}, latitude:{value['latitude']}}})"
        if "z" in value:
            return f"point({{x:{value['x']}, y:{value['y']}, z:{value['z']}}})"
        return f"point({{x:{value['x']}, y:{value['y']}}})"
    else:
        raise ValueError(f"Unknown datatype: {datatype}")


def get_opposite_relation_node(relation, node):
    if node == relation.in_node:
        return relation.out_node
    return relation.in_node


def process_returned_query_value(value, datatype):
    if datatype == "STRING":
        return str(value)
    elif datatype == "DATE":
        return value.iso_format()
    elif datatype == "TIME":
        return value.iso_format()
    elif datatype == "DATETIME":
        return value.iso_format()
    elif datatype == "LOCALDATETIME":
        return value.iso_format()
    elif datatype == "DURATION":
        return str(value)
    elif datatype == "INTEGER":
        return value
    elif datatype == "FLOAT":
        return value
    elif datatype == "BOOLEAN":
        return value
    elif datatype == "UUID":
        return value
    elif datatype == "POINT":
        # WGS84 (longitude/latitude)
        if value.srid in (4326, 4979):
            result = {
                "longitude": value.longitude,
                "latitude": value.latitude,
            }
            if hasattr(value, "height"):
                result["height"] = value.height
            return result
        # Cartesian (x/y/z)
        result = {
            "x": value.x,
            "y": value.y,
        }
        if hasattr(value, "z"):
            result["z"] = value.z
        return result
    else:
        raise ValueError(f"Unknown datatype: {datatype}")
