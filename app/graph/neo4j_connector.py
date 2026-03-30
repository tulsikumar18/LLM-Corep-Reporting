# app/graph/neo4j_connector.py

from neo4j import GraphDatabase
from neo4j.exceptions import ServiceUnavailable


class Neo4jConnector:
    """
    PRISM Neo4j Connector
    Handles database connection, session execution,
    and constraint initialization.
    """

    def __init__(self, uri: str, user: str, password: str):
        try:
            self.driver = GraphDatabase.driver(uri, auth=(user, password))
            self.driver.verify_connectivity()
            print("[INFO] Connected to Neo4j successfully.")
        except ServiceUnavailable as e:
            print("[ERROR] Cannot connect to Neo4j.")
            raise e

    def close(self):
        self.driver.close()
        print("[INFO] Neo4j connection closed.")

    
    def execute_query(self, query, params=None):
        with self.driver.session() as session:
            result = session.run(query, params or {})
            return [record.data() for record in result]

    # ----------------------------------------
    # Initialize Constraints (Important)
    # ----------------------------------------
    def initialize_constraints(self):
        constraints = [

        # Unique Rule citation
         """
            CREATE CONSTRAINT rule_citation_unique IF NOT EXISTS
            FOR (r:Rule)
            REQUIRE r.citation IS UNIQUE
        """,

        # ✅ Versioned Clause uniqueness
            """
            CREATE CONSTRAINT clause_version_unique IF NOT EXISTS
            FOR (c:Clause)
            REQUIRE (c.clause_id, c.version_number) IS UNIQUE
            """,

        # Unique Obligation ID
            """
            CREATE CONSTRAINT obligation_id_unique IF NOT EXISTS
            FOR (o:Obligation)
            REQUIRE o.obligation_id IS UNIQUE
            """
        ]

        for constraint in constraints:
            self.execute_query(constraint)

        print("[INFO] Neo4j constraints initialized.")

        
        
# if __name__ == "__main__":
#     connector = Neo4jConnector(
#         uri="bolt://localhost:7687",
#         user="neo4j",
#         password="yamuna24"
#     )

#     connector.initialize_constraints()
#     connector.close()


if __name__ == "__main__":
    connector = Neo4jConnector(
        uri="bolt://localhost:7687",  # from Neo4j Desktop
        user="neo4j",                  # default user
        password="yamuna24"  # must match what you set
    )

    connector.initialize_constraints()
    connector.close()
