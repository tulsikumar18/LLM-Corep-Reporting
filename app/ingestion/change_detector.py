class ChangeDetector:
    """
    Detects article-level and clause-level changes
    by comparing incoming snapshot with Neo4j graph.
    """

    def __init__(self, connector):
        self.connector = connector

    def detect_changes(self, incoming_articles):

        summary = {
            "new_articles": 0,
            "updated_articles": 0,
            "unchanged_articles": 0,
            "total_articles": len(incoming_articles)
        }

        for article in incoming_articles:

            article_number = article["article_number"]
            new_hash = article["version_hash"]

            # -----------------------------
            # Check if rule exists
            # -----------------------------
            query = """
            MATCH (r:Rule {citation: $citation})
            RETURN r.version_hash AS version_hash
            """

            result = self.connector.execute_query(
                query,
                {"citation": article_number}
            )

            # -----------------------------
            # Article is NEW
            # -----------------------------
            if not result:
                summary["new_articles"] += 1

                for clause in article["clauses"]:
                    clause["status"] = "new"

                continue

            old_hash = result[0]["version_hash"]

            # -----------------------------
            # Article UNCHANGED
            # -----------------------------
            if old_hash == new_hash:
                summary["unchanged_articles"] += 1

                for clause in article["clauses"]:
                    clause["status"] = "unchanged"

                continue

            # -----------------------------
            # Article UPDATED
            # -----------------------------
            summary["updated_articles"] += 1

            for clause in article["clauses"]:

                clause_id = clause["clause_id"]
                clause_hash = new_hash  # same hash strategy as your loader

                check_clause_query = """
                MATCH (c:Clause {clause_id: $clause_id, is_active: true})
                RETURN c.version_hash AS version_hash
                """

                clause_result = self.connector.execute_query(
                    check_clause_query,
                    {"clause_id": clause_id}
                )

                if not clause_result:
                    clause["status"] = "new"

                else:
                    old_clause_hash = clause_result[0]["version_hash"]

                    if old_clause_hash == clause_hash:
                        clause["status"] = "unchanged"
                    else:
                        clause["status"] = "updated"

        return {
            "summary": summary,
            "articles": incoming_articles
        }
