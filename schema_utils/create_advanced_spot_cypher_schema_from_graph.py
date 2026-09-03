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



def get_classes(conn):
    sample_query = 'CALL db.labels() YIELD label RETURN label'
    results = conn.query(sample_query)
    classes = [i["label"] for i in results]
    cl = {}
    for i in classes:
        if ":" in i:
            i = f"`{i}`"
        cl[i] = {'description': '', 'properties': {}}
    return cl

def get_classes_properties(conn, class_name):
    sample_query = f'MATCH (n:{class_name}) RETURN DISTINCT keys(n) AS properties'
    results = conn.query(sample_query)
    properties = {}
    for i in results:
        for j in i:
            for k in j:
                if k not in properties:
                    #properties[k] = {"description": '', "type": ''}
                    properties[k] = {"description": "", "type": 'STRING'}

    return properties

def get_relations(conn):
    sample_query = "MATCH (n1)-[r]->(n2) RETURN DISTINCT labels(n1) AS fromNodeTypes, type(r) AS relationType, labels(n2) AS toNodeTypes"
    results = conn.query(sample_query)
    rels = set()
    for i in results:
        rels.add((i['relationType'],i['fromNodeTypes'][0],i['toNodeTypes'][0]))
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

        relations.append({
            "label": lab,
            "description": "",
            "domain": dom,
            "range": ran,
            "reverse_description": "",
            "properties": {}
            })
    return relations   

def get_relation_properties(conn, r):
    rel_name = r["label"]
    domain = r["domain"]
    r_range = r["range"]
    sample_query = f'MATCH (n:{domain})-[r:{rel_name}]->(x:{r_range}) RETURN DISTINCT keys(r) AS properties'
    results = conn.query(sample_query)
    properties = {}
    for i in results:
        for j in i:
            for k in j:
                if k not in properties:
                    properties[k] = {"description": '', "type": ''}
    return properties


if __name__=="__main__":

    
    uri = "bolt://localhost:7687"  # Default URI
    user = "neo4j"
    password = "neo4jneo4j"

    OUTPUT_FILE = 'graph_schema.json'

    # Create a connection
    conn = Neo4jConnection(uri, user, password)

    classes = get_classes(conn)

    for c in classes:
        classes[c]["properties"] = get_classes_properties(conn, c)
        
    relations = get_relations(conn)

    for r in relations:
        r["properties"] = get_relation_properties(conn, r)

    
    conn.close()
    
    schema = {
        'classes': classes,
        'relations': relations
    }    

    with open(OUTPUT_FILE, 'w') as json_file:
        json.dump(schema, json_file, indent=4)

