from app.graph.neo4j_connector import Neo4jConnector

def verify_neo4j():
    connector = Neo4jConnector(
        uri="bolt://localhost:7687",
        user="neo4j",
        password="yamuna24"
    )
    
    print("\n--- PHASE 4: NEO4J VERIFICATION ---")
    
    # 1. Count nodes
    res = connector.execute_query("MATCH (n) RETURN count(n) as count;")
    print(f"1) Node Count Verification: {res[0]['count']}")
    
    # 2. Labels
    res = connector.execute_query("CALL db.labels();")
    labels = [r['label'] for r in res]
    print(f"2) Node Labels Verification: {labels}")
    
    # 3. Relationship Types
    res = connector.execute_query("CALL db.relationshipTypes();")
    rels = [r['relationshipType'] for r in res]
    print(f"3) Relationship Types Verification: {rels}")
    
    connector.close()

if __name__ == "__main__":
    verify_neo4j()
