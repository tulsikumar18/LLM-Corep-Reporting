import os
import json

from app.graph.neo4j_connector import Neo4jConnector
from app.graph.graph_loader import GraphLoader
from app.ingestion.change_detector import ChangeDetector


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

STRUCTURED_INPUT_PATH = os.path.join(
    BASE_DIR,
    "data",
    "processed",
    "latest_snapshot.json"
)


def load_snapshot():
    if not os.path.exists(STRUCTURED_INPUT_PATH):
        raise Exception("Snapshot file not found. Run scraper first.")

    with open(STRUCTURED_INPUT_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def run_ingestion():

    print("PRISM Snapshot Ingestion Starting...\n")

    snapshot = load_snapshot()
    articles = snapshot.get("articles", [])

    if not articles:
        raise Exception("No articles found in snapshot.")

    # -----------------------------
    # Connect to Neo4j
    # -----------------------------
    connector = Neo4jConnector(
        uri="bolt://localhost:7687",
        user="neo4j",
        password="yamuna24"
    )

    # -----------------------------
    # Detect changes
    # -----------------------------
    detector = ChangeDetector(connector)
    change_results = detector.detect_changes(articles)

    print("Change Detection Summary:")
    print(change_results["summary"])

    # -----------------------------
    # Clause-Level Logging (Grouped)
    # -----------------------------
    new_count = 0
    updated_count = 0
    unchanged_count = 0

    print("\nDetailed Clause Change Log:")

    for article in change_results["articles"]:

        article_number = article["article_number"]

        print(f"\nARTICLE {article_number}")
        print("-" * 50)

        for clause in article["clauses"]:

            clause_id = clause["clause_id"]
            status = clause.get("status", "unknown").upper()

            print(f"Clause {clause_id} → {status}")

            if status == "NEW":
                new_count += 1
            elif status == "UPDATED":
                updated_count += 1
            elif status == "UNCHANGED":
                unchanged_count += 1

    # -----------------------------
    # Load into graph
    # -----------------------------
    loader = GraphLoader(connector)
    loader.load_articles(change_results["articles"])

    # -----------------------------
    # Final Clause Summary
    # -----------------------------
    print("\nClause Change Summary")
    print("-" * 50)
    print(f"NEW       : {new_count}")
    print(f"UPDATED   : {updated_count}")
    print(f"UNCHANGED : {unchanged_count}")

    connector.close()

    print("\nIngestion complete.")
    print(f"Articles processed: {len(articles)}")


if __name__ == "__main__":
    run_ingestion()
