from neo4j import GraphDatabase
import json


class Neo4jConnection:
    def __init__(self, uri, user, password):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        self.driver.close()

    def query(self, query, parameters=None):
        with self.driver.session() as session:
            result = session.run(query, parameters)
            return [record for record in result]


def _disambiguate_prop_type(prop):
    if prop == "STRING NOT NULL":
        return "STRING"
    elif prop == "DATE NOT NULL":
        return "DATE"
    elif prop == "INTEGER NOT NULL":
        return "INTEGER"
    elif prop == "FLOAT NOT NULL":
        return "FLOAT"
    elif prop == "TIME NOT NULL":
        return "TIME"
    elif prop == "ZONED DATETIME NOT NULL":
        return "DATETIME"
    elif prop == "LOCAL DATETIME NOT NULL":
        return "LOCALDATETIME"
    elif prop == "BOOLEAN NOT NULL":
        return "BOOLEAN"
    elif prop == "POINT NOT NULL":
        return "POINT"
    elif prop == "DURATION NOT NULL":
        return "DURATION"
    elif prop == "UUID NOT NULL":
        return "UUID"
    elif prop.startswith("LIST"):
        p = prop.split("<")[1].split(">")[0]
        try:
            p_t = _disambiguate_prop_type(p)
        except:
            raise ValueError(f"Unknown property type encountered: {prop}")
        return f"LIST[{p_t}]"
    else:
        raise ValueError(f"Unknown property type encountered: {prop}")


def _get_class_property_type(conn, class_name, property_name):

    sample_query = f"MATCH (n:{class_name}) WHERE n.{property_name} is NOT NULL RETURN DISTINCT valueType(n.{property_name}) AS type"
    results = conn.query(sample_query)
    if len(results) > 1:
        raise ValueError(
            f"Found multiple  types for same node {class_name} property {property_name}: {results}"
        )
    prop_type = results[0]["type"]
    prop_type = _disambiguate_prop_type(prop_type)
    return prop_type


def _get_relation_property_type(conn, domain, rel_name, range, property_name):
    sample_query = f"MATCH (n:{domain})-[r:{rel_name}]->(x:{range}) WHERE r.{property_name} is NOT NULL RETURN DISTINCT valueType(r.{property_name}) AS type"
    results = conn.query(sample_query)
    if len(results) > 1:
        raise ValueError(
            f"Found multiple types for same relation {rel_name} property {property_name}: {results}"
        )
    prop_type = results[0]["type"]
    prop_type = _disambiguate_prop_type(prop_type)
    return prop_type


def get_classes(conn):
    sample_query = "CALL db.labels() YIELD label RETURN label"
    results = conn.query(sample_query)
    classes = [i["label"] for i in results]
    cl = {}
    for i in classes:
        if ":" in i:
            i = f"`{i}`"
        cl[i] = {"description": "", "properties": {}}
    return cl


def get_classes_properties(conn, class_name):
    sample_query = f"MATCH (n:{class_name}) RETURN DISTINCT keys(n) AS properties"
    results = conn.query(sample_query)
    properties = {}
    for i in results:
        for j in i:
            for k in j:
                if ":" in k:
                    k = f"`{k}`"
                if k not in properties:
                    prop_type = _get_class_property_type(conn, class_name, k)
                    properties[k] = {"description": "", "type": prop_type}

    return properties


def get_relations(conn):
    sample_query = "MATCH (n1)-[r]->(n2) RETURN DISTINCT labels(n1) AS fromNodeTypes, type(r) AS relationType, labels(n2) AS toNodeTypes"
    results = conn.query(sample_query)
    rels = set()
    for i in results:
        rels.add((i["relationType"], i["fromNodeTypes"][0], i["toNodeTypes"][0]))
    relations = []
    for i in rels:
        lab = i[0]
        dom = i[1]
        ran = i[2]
        if ":" in lab:
            lab = f"`{lab}`"
        if ":" in dom:
            dom = f"`{dom}`"
        if ":" in ran:
            ran = f"`{ran}`"

        relations.append(
            {
                "label": lab,
                "description": "",
                "domain": dom,
                "range": ran,
                "reverse_description": "",
                "properties": {},
            }
        )
    return relations


def get_relation_properties(conn, r):
    rel_name = r["label"]
    domain = r["domain"]
    r_range = r["range"]
    sample_query = f"MATCH (n:{domain})-[r:{rel_name}]->(x:{r_range}) RETURN DISTINCT keys(r) AS properties"
    results = conn.query(sample_query)
    properties = {}
    for i in results:
        for j in i:
            for k in j:
                if ":" in k:
                    k = f"`{k}`"
                if k not in properties:
                    prop_type = _get_relation_property_type(
                        conn, domain, rel_name, r_range, k
                    )
                    properties[k] = {"description": "", "type": prop_type}
    return properties


if __name__ == "__main__":

    uri = "bolt://localhost:7687"  # Default URI
    user = "neo4j"
    password = "neo4jneo4j"

    OUTPUT_FILE = "../graph_schema.json"

    # Create a connection
    conn = Neo4jConnection(uri, user, password)

    classes = get_classes(conn)

    for c in classes:
        classes[c]["properties"] = get_classes_properties(conn, c)

    relations = get_relations(conn)

    for r in relations:
        r["properties"] = get_relation_properties(conn, r)

    conn.close()

    schema = {"classes": classes, "relations": relations}

    with open(OUTPUT_FILE, "w") as json_file:
        json.dump(schema, json_file, indent=4)
