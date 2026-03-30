from app.graph.neo4j_connector import Neo4jConnector

connector = Neo4jConnector(
    uri="bolt://localhost:7687",
    user="neo4j",
    password="yamuna24"
)
connector.execute_query("MATCH (n) DETACH DELETE n;")
print("Database cleared.")
connector.close()
