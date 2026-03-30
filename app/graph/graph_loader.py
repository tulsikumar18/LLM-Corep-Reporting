# app/graph/graph_loader.py

from datetime import datetime
from app.graph.ontology import Labels, Relationships


class GraphLoader:
    """
    Deterministic Graph Loader
    Inserts structured regulatory data into Neo4j
    following PRISM ontology.
    """

    def __init__(self, connector):
        self.connector = connector

    def load_articles(self, structured_articles):

        for article in structured_articles:
            self._create_regulation_node(article)
            self._create_rule_node(article)

            for clause in article["clauses"]:
                self._create_clause_node(article, clause)

                for obligation in clause["obligations"]:
                    self._create_obligation_node(article, clause, obligation)

    # --------------------------------------------------
    # Regulation Node
    # --------------------------------------------------

    def _create_regulation_node(self, article):

        query = f"""
        MERGE (reg:{Labels.REGULATION} {{name: $regulation}})
        SET reg.jurisdiction = $jurisdiction,
            reg.source_id = $source_id
        """

        self.connector.execute_query(query, {
            "regulation": article["regulation"],
            "jurisdiction": "UK",
            "source_id": article["source_id"]
        })

    # --------------------------------------------------
    # Rule Node
    # --------------------------------------------------

    def _create_rule_node(self, article):

        timestamp = datetime.utcnow().isoformat()

        query = f"""
        MERGE (r:{Labels.RULE} {{citation: $citation}})
        SET r.text = $text,
            r.source_url = $url,
            r.effective_date = $effective_date,
            r.version_hash = $version_hash,
            r.source_id = $source_id,
            r.jurisdiction = 'UK',
            r.risk_type = 'CCR',
            r.last_updated = $timestamp

        WITH r
        MATCH (reg:{Labels.REGULATION} {{name: $regulation}})
        MERGE (reg)-[:{Relationships.CONTAINS}]->(r)
        """

        self.connector.execute_query(query, {
            "citation": article["article_number"],
            "text": article["article_title"],
            "url": article["source_url"],
            "effective_date": article["effective_date"],
            "version_hash": article["version_hash"],
            "source_id": article["source_id"],
            "timestamp": timestamp,
            "regulation": article["regulation"]
        })

    # --------------------------------------------------
    # Clause Node
    # --------------------------------------------------



    def _create_clause_node(self, article, clause):

        clause_id = clause["clause_id"]
        new_hash = article["version_hash"]
        today = datetime.utcnow().strftime("%Y-%m-%d")

        # ----------------------------------------
        # 1️⃣ Check active version
        # ----------------------------------------

        check_query = f"""
        MATCH (c:{Labels.CLAUSE} {{clause_id: $clause_id, is_active: true}})
        RETURN c.version_hash AS version_hash,
            c.version_number AS version_number
        """

        result = self.connector.execute_query(
            check_query,
            {"clause_id": clause_id}
        )

        # ----------------------------------------
        # 2️⃣ If no existing → create v1
        # ----------------------------------------

        if not result:

            create_query = f"""
            CREATE (c:{Labels.CLAUSE} {{
                clause_id: $clause_id,
                text: $text,
                contains_conditional: $conditional,
                source_url: $url,
                effective_date: $effective_date,
                version_hash: $version_hash,
                source_id: $source_id,
                jurisdiction: 'UK',
                risk_type: 'CCR',
                version_number: 1,
                is_active: true,
                superseded_date: null
            }})

            WITH c
            MATCH (r:{Labels.RULE} {{citation: $citation}})
            MERGE (r)-[:{Relationships.CONTAINS}]->(c)
            """

            self.connector.execute_query(create_query, {
                "clause_id": clause_id,
                "text": clause["text"],
                "conditional": clause["contains_conditional"],
                "url": article["source_url"],
                "effective_date": article["effective_date"],
                "version_hash": new_hash,
                "source_id": article["source_id"],
                "citation": article["article_number"]
            })

            print(f"[CLAUSE] {clause_id} → NEW")
            return

        # ----------------------------------------
        # 3️⃣ If exists → compare hash
        # ----------------------------------------

        old_hash = result[0]["version_hash"]
        old_version = result[0]["version_number"]

        if old_hash == new_hash:
            print(f"[CLAUSE] {clause_id} → UNCHANGED")
            return

        # ----------------------------------------
        # 4️⃣ If changed → version bump
        # ----------------------------------------

        deactivate_query = f"""
        MATCH (c:{Labels.CLAUSE} {{clause_id: $clause_id, is_active: true}})
        SET c.is_active = false,
            c.superseded_date = $today
        """

        self.connector.execute_query(deactivate_query, {
            "clause_id": clause_id,
            "today": today
        })

        new_version = old_version + 1

        amend_query = f"""
        MATCH (old:{Labels.CLAUSE} {{clause_id: $clause_id}})
        WHERE old.version_number = $old_version

        CREATE (new:{Labels.CLAUSE} {{
            clause_id: $clause_id,
            text: $text,
            contains_conditional: $conditional,
            source_url: $url,
            effective_date: $effective_date,
            version_hash: $version_hash,
            source_id: $source_id,
            jurisdiction: 'UK',
            risk_type: 'CCR',
            version_number: $new_version,
            is_active: true,
            superseded_date: null
        }})

        CREATE (new)-[:{Relationships.AMENDS}]->(old)

        WITH new
        MATCH (r:{Labels.RULE} {{citation: $citation}})
        MERGE (r)-[:{Relationships.CONTAINS}]->(new)
        """

        self.connector.execute_query(amend_query, {
            "clause_id": clause_id,
            "text": clause["text"],
            "conditional": clause["contains_conditional"],
            "url": article["source_url"],
            "effective_date": article["effective_date"],
            "version_hash": new_hash,
            "source_id": article["source_id"],
            "new_version": new_version,
            "old_version": old_version,
            "citation": article["article_number"]
        })

        print(f"[CLAUSE] {clause_id} → UPDATED (v{new_version})")


    # --------------------------------------------------
    # Obligation Node
    # --------------------------------------------------

    def _create_obligation_node(self, article, clause, obligation):

        obligation_id = f"{clause['clause_id']}_OBL"

        query = f"""
        MERGE (o:{Labels.OBLIGATION} {{obligation_id: $obligation_id}})
        SET o.text = $text,
            o.obligation_type = $type,
            o.source_url = $url,
            o.effective_date = $effective_date,
            o.version_hash = $version_hash,
            o.source_id = $source_id,
            o.jurisdiction = 'UK',
            o.risk_type = 'CCR'

        WITH o
        MATCH (c:{Labels.CLAUSE} {{clause_id: $clause_id}})
        MERGE (c)-[:{Relationships.IMPOSES}]->(o)
        """

        self.connector.execute_query(query, {
            "obligation_id": obligation_id,
            "text": obligation["obligation_text"],
            "type": obligation["obligation_type"],
            "url": article["source_url"],
            "effective_date": article["effective_date"],
            "version_hash": article["version_hash"],
            "source_id": article["source_id"],
            "clause_id": clause["clause_id"]
        })
    def upsert_clause(tx, clause_data):
        """
        Handles versioned clause insertion with AMENDS relationship.
        """

        clause_id = clause_data["clause_id"]
        new_hash = clause_data["version_hash"]
        today = datetime.utcnow().strftime("%Y-%m-%d")

        # 1️⃣ Get active version
        result = tx.run(
            f"""
            MATCH (c:{Labels.CLAUSE} {{clause_id: $clause_id, is_active: true}})
            RETURN c.version_hash AS version_hash,
                c.version_number AS version_number,
                id(c) AS node_id
            """,
            clause_id=clause_id,
        ).single()

        # 2️⃣ If no existing version → create v1
        if result is None:
            tx.run(
                f"""
                CREATE (c:{Labels.CLAUSE} $props)
                """,
                props={
                    **clause_data,
                    "version_number": 1,
                    "is_active": True,
                    "superseded_date": None,
                },
            )
            return "created_v1"

        old_hash = result["version_hash"]
        old_version = result["version_number"]
        old_node_id = result["node_id"]

        # 3️⃣ If unchanged → skip
        if old_hash == new_hash:
            return "unchanged"

        # 4️⃣ If changed → version bump

        # Deactivate old
        tx.run(
            f"""
            MATCH (c)
            WHERE id(c) = $node_id
            SET c.is_active = false,
                c.superseded_date = $today
            """,
            node_id=old_node_id,
            today=today,
        )

        # Create new version
        new_version = old_version + 1

        tx.run(
            f"""
            MATCH (old)
            WHERE id(old) = $node_id

            CREATE (new:{Labels.CLAUSE} $props)

            CREATE (new)-[:{Relationships.AMENDS}]->(old)
            """,
            node_id=old_node_id,
            props={
                **clause_data,
                "version_number": new_version,
                "is_active": True,
                "superseded_date": None,
            },
        )

        return "amended"