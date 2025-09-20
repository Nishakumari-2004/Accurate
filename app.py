import sqlite3
import re
from flask import Flask, request, jsonify, render_template

app = Flask(__name__)

def get_db_connection():
    """Establish a connection to the SQLite database."""
    conn = sqlite3.connect('hackathon.db')
    conn.row_factory = sqlite3.Row  # Allows accessing columns by name
    return conn

def parse_query_to_sql(query):
    """
    Converts natural language query to SQL using a rule-based approach.
    Returns a dictionary with the SQL query, parameters, and response format hint.
    """
    query = query.lower().strip()

    # Intent 1: Get Order Status for a Candidate
    status_match = re.search(r"status of(?: order for)? ([\w\s']+)", query)
    if status_match:
        candidate_name = status_match.group(1).strip()
        sql = """
            SELECT
                o.order_id AS "Order ID",
                s.subject_name AS "Candidate Name",
                st.Status AS "Order Status",
                p.package_name AS "Package"
            FROM Order_Request o
            JOIN Subject s ON o.order_SubjectID = s.subject_id
            JOIN Package p ON o.Order_packageCode = p.package_code
            JOIN Search_status st ON o.Order_status = st.Status_code
            WHERE s.subject_name LIKE ?
            ORDER BY o.order_id DESC;
        """
        return {"sql": sql, "params": ('%' + candidate_name + '%',), "format": "table"}

    # Intent 2: Count Orders by Status
    count_match = re.search(r"(how many|count).* (pending|draft|completed|cancelled)", query)
    if count_match:
        status_keyword = count_match.group(2).strip()
        sql = """
            SELECT COUNT(o.order_id) AS "Count"
            FROM Order_Request o
            JOIN Search_status st ON o.Order_status = st.Status_code
            WHERE st.Status LIKE ?;
        """
        return {"sql": sql, "params": ('%' + status_keyword + '%',), "format": "stat"}

    # Intent 3: Find company by name
    company_match = re.search(r"(find|search for|details for) company ([\w\s\.]+)", query)
    if company_match:
        company_name = company_match.group(2).strip()
        sql = """
            SELECT comp_name AS "Company Name", comp_code AS "Company Code"
            FROM Company
            WHERE comp_name LIKE ?;
        """
        return {"sql": sql, "params": ('%' + company_name + '%',), "format": "table"}

    # Intent 4: Get Search Components for a Candidate
    search_match = re.search(r"(?:what are the|show|list|tell me about) (?:the |his |her )?(?:search components|searches) for ([\w\s']+)", query)
    if search_match:
        candidate_name = search_match.group(1).strip()
        sql = """
            SELECT
                s.SearchId AS "Search ID",
                stype.search_type AS "Search Type",
                sstat.Status AS "Status",
                s.county_name AS "County",
                s.state_code AS "State",
                s.sub_status AS "Notes"
            FROM Search s
            JOIN Subject sub ON s.subject_id = sub.subject_id
            JOIN Search_status sstat ON s.search_status = sstat.Status_code
            JOIN Search_Type stype ON s.search_type_code = stype.search_type_code
            WHERE sub.subject_name LIKE ?;
        """
        return {"sql": sql, "params": ('%' + candidate_name + '%',), "format": "table"}

    # Fallback if no intent matched
    return None

@app.route('/')
def index():
    """Renders the main chat page."""
    return render_template('index.html')

@app.route('/query', methods=['POST'])
def handle_query():
    """API endpoint to process natural language queries."""
    user_query = request.json.get('query')
    if not user_query:
        return jsonify({"error": "No query provided"}), 400

    query_plan = parse_query_to_sql(user_query)

    if not query_plan:
        return jsonify({
            "error": "Sorry, I can't answer that. Try asking 'status of [name]' or 'how many orders are pending?'",
            "format": "error"
        })

    try:
        conn = get_db_connection()
        results = conn.execute(query_plan['sql'], query_plan['params']).fetchall()
        conn.close()

        data = [dict(row) for row in results]
        if not data:
            return jsonify({"data": "No results found for your query.", "format": "message"})

        return jsonify({"data": data, "format": query_plan['format']})
    except Exception as e:
        print(f"Database Error: {e}")
        return jsonify({"error": "A database error occurred."}), 500

if __name__ == '__main__':
    app.run(debug=True)
