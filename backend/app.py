import os
import psycopg2
from psycopg2.extras import RealDictCursor
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)

# ---------- DB ----------
def get_conn():
    return psycopg2.connect(
        host=os.getenv("PGHOST", "localhost"),
        port=os.getenv("PGPORT", "5432"),
        user=os.getenv("PGUSER", "postgres"),
        password=os.getenv("PGPASSWORD", ""),
        dbname=os.getenv("PGDATABASE", "tablero_ia"),
    )

# Si la tabla ya la hiciste a mano en pgAdmin, esto no hace nada.
def ensure_table():
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS reto (
              id SERIAL PRIMARY KEY,
              titulo VARCHAR(150) NOT NULL,
              descripcion VARCHAR(300) NOT NULL,
              categoria VARCHAR(50) NOT NULL,
              dificultad VARCHAR(10) NOT NULL,
              estado VARCHAR(15) NOT NULL,
              created_at TIMESTAMP NOT NULL DEFAULT NOW(),
              updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
              CONSTRAINT chk_dificultad CHECK (dificultad IN ('bajo','medio','alto')),
              CONSTRAINT chk_estado     CHECK (estado IN ('pendiente','proceso','completado'))
            );
        """)
        conn.commit()

ensure_table()

# ---------- Helpers ----------
VALID_DIFICULTAD = {"bajo", "medio", "alto"}
VALID_ESTADO = {"pendiente", "proceso", "completado"}

def validate_payload(data, partial=False):
    """Valida campos. Si partial=True, permite payloads incompletos (para PATCH/PUT selectivo)."""
    errors = []

    def req(k):
        if not partial and (data.get(k) is None or str(data.get(k)).strip() == ""):
            errors.append(f"{k} es obligatorio")

    # requeridos en creación
    if not partial:
        for k in ("titulo", "descripcion", "categoria", "dificultad", "estado"):
            req(k)

    # validar valores si vienen
    dif = data.get("dificultad")
    if dif is not None and str(dif).strip() not in VALID_DIFICULTAD:
        errors.append("dificultad debe ser: bajo | medio | alto")

    est = data.get("estado")
    if est is not None and str(est).strip() not in VALID_ESTADO:
        errors.append("estado debe ser: pendiente | proceso | completado")

    return errors

# ---------- Rutas ----------
@app.route("/", methods=["GET"])
def health():
    return {"status": "ok", "msg": "API Retos OK. Usa /api/retos"}, 200

# Crear reto
@app.route("/api/retos", methods=["POST"])
def crear_reto():
    data = request.get_json(silent=True) or {}
    errs = validate_payload(data)
    if errs:
        return jsonify({"errors": errs}), 400

    with get_conn() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("""
            INSERT INTO reto (titulo, descripcion, categoria, dificultad, estado)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id, titulo, descripcion, categoria, dificultad, estado, created_at, updated_at;
        """, (
            data["titulo"].strip(),
            data["descripcion"].strip(),
            data["categoria"].strip(),
            data["dificultad"].strip(),
            data["estado"].strip(),
        ))
        row = cur.fetchone()
        conn.commit()
    return jsonify(row), 201

# Listar + Filtros (?categoria=...&dificultad=...&estado=...)
@app.route("/api/retos", methods=["GET"])
def listar_retos():
    categoria = request.args.get("categoria")
    dificultad = request.args.get("dificultad")
    estado = request.args.get("estado")

    clauses, params = [], []
    if categoria:
        clauses.append("categoria = %s")
        params.append(categoria)
    if dificultad:
        clauses.append("dificultad = %s")
        params.append(dificultad)
    if estado:
        clauses.append("estado = %s")
        params.append(estado)

    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    sql = f"""
        SELECT id, titulo, descripcion, categoria, dificultad, estado, created_at, updated_at
        FROM reto
        {where}
        ORDER BY id;
    """

    with get_conn() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()
    return jsonify(rows), 200

# Obtener uno
@app.route("/api/retos/<int:reto_id>", methods=["GET"])
def obtener_reto(reto_id):
    with get_conn() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("""
            SELECT id, titulo, descripcion, categoria, dificultad, estado, created_at, updated_at
            FROM reto WHERE id=%s;
        """, (reto_id,))
        row = cur.fetchone()
    if not row:
        return jsonify({"error": "Reto no encontrado"}), 404
    return jsonify(row), 200

# Editar completo
@app.route("/api/retos/<int:reto_id>", methods=["PUT"])
def editar_reto(reto_id):
    data = request.get_json(silent=True) or {}
    errs = validate_payload(data)
    if errs:
        return jsonify({"errors": errs}), 400

    with get_conn() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("""
            UPDATE reto
               SET titulo=%s, descripcion=%s, categoria=%s, dificultad=%s, estado=%s, updated_at=NOW()
             WHERE id=%s
         RETURNING id, titulo, descripcion, categoria, dificultad, estado, created_at, updated_at;
        """, (
            data["titulo"].strip(),
            data["descripcion"].strip(),
            data["categoria"].strip(),
            data["dificultad"].strip(),
            data["estado"].strip(),
            reto_id
        ))
        row = cur.fetchone()
        conn.commit()
    if not row:
        return jsonify({"error": "Reto no encontrado"}), 404
    return jsonify(row), 200

# Actualizar SOLO estado
@app.route("/api/retos/<int:reto_id>/estado", methods=["PATCH"])
def actualizar_estado(reto_id):
    data = request.get_json(silent=True) or {}
    estado = (data.get("estado") or "").strip()
    if estado not in VALID_ESTADO:
        return jsonify({"error": "estado debe ser: pendiente | proceso | completado"}), 400

    with get_conn() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("""
            UPDATE reto SET estado=%s, updated_at=NOW()
             WHERE id=%s
         RETURNING id, titulo, descripcion, categoria, dificultad, estado, created_at, updated_at;
        """, (estado, reto_id))
        row = cur.fetchone()
        conn.commit()
    if not row:
        return jsonify({"error": "Reto no encontrado"}), 404
    return jsonify(row), 200

# Eliminar
@app.route("/api/retos/<int:reto_id>", methods=["DELETE"])
def eliminar_reto(reto_id):
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM reto WHERE id=%s RETURNING id;", (reto_id,))
        deleted = cur.fetchone()
        conn.commit()
    if not deleted:
        return jsonify({"error": "Reto no encontrado"}), 404
    return jsonify({"mensaje": "Reto eliminado"}), 200

# Run
if __name__ == "__main__":
    port = int(os.getenv("FLASK_PORT", "4100"))
    app.run(debug=True, port=port)
