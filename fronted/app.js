const API = "http://127.0.0.1:4100/api";

const tbody = document.getElementById("tbody");
const form = document.getElementById("reto-form");
const cancelar = document.getElementById("cancelar");
const formTitle = document.getElementById("form-title");

const idI = document.getElementById("id");
const tI = document.getElementById("titulo");
const dI = document.getElementById("descripcion");
const cI = document.getElementById("categoria");
const difI = document.getElementById("dificultad");
const estI = document.getElementById("estado");

const fCat = document.getElementById("f_categoria");
const fDif = document.getElementById("f_dificultad");
const fEst = document.getElementById("f_estado");
const btnFiltrar = document.getElementById("filtrar");
const btnLimpiar = document.getElementById("limpiar");

const esc = s => String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;")
  .replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#039;");

async function listar(params={}) {
  const q = new URLSearchParams(params);
  const r = await fetch(`${API}/retos${q.toString() ? `?${q}` : ""}`);
  if (!r.ok) return alert("Error al listar");
  const data = await r.json();
  tbody.innerHTML = "";
  data.forEach(x => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${x.id}</td>
      <td>${esc(x.titulo)}</td>
      <td>${esc(x.descripcion)}</td>
      <td>${esc(x.categoria)}</td>
      <td>${x.dificultad}</td>
      <td>
        <select onchange="cambiarEstado(${x.id}, this.value)">
          ${["pendiente","proceso","completado"]
            .map(op => `<option value="${op}" ${op===x.estado?"selected":""}>${op}</option>`).join("")}
        </select>
      </td>
      <td>
        <button onclick="editar(${x.id}, '${esc(x.titulo)}','${esc(x.descripcion)}','${esc(x.categoria)}','${x.dificultad}','${x.estado}')">Editar</button>
        <button class="secondary" onclick="eliminar(${x.id})">Eliminar</button>
      </td>`;
    tbody.appendChild(tr);
  });
}

window.cambiarEstado = async (id, estado) => {
  const r = await fetch(`${API}/retos/${id}/estado`, {
    method:"PATCH", headers:{ "Content-Type":"application/json" },
    body: JSON.stringify({ estado })
  });
  if (!r.ok) alert("No se pudo actualizar el estado");
};

window.editar = (id,titulo,descripcion,categoria,dificultad,estado) => {
  idI.value = id; tI.value = titulo; dI.value = descripcion; cI.value = categoria;
  difI.value = dificultad; estI.value = estado;
  formTitle.textContent = "Editar Reto"; cancelar.hidden = false;
};

window.eliminar = async (id) => {
  if (!confirm("¿Eliminar reto?")) return;
  const r = await fetch(`${API}/retos/${id}`, { method:"DELETE" });
  if (!r.ok) return alert("No se pudo eliminar");
  listar(getParams());
};

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const payload = {
    titulo: tI.value.trim(),
    descripcion: dI.value.trim(),
    categoria: cI.value.trim(),
    dificultad: difI.value,
    estado: estI.value
  };

  let r;
  if (!idI.value) {
    r = await fetch(`${API}/retos`, {
      method:"POST", headers:{ "Content-Type":"application/json" },
      body: JSON.stringify(payload)
    });
  } else {
    r = await fetch(`${API}/retos/${idI.value}`, {
      method:"PUT", headers:{ "Content-Type":"application/json" },
      body: JSON.stringify(payload)
    });
  }
  if (!r.ok) { alert("Error al guardar"); return; }
  limpiar(); listar(getParams());
});

function limpiar() {
  idI.value=""; tI.value=""; dI.value=""; cI.value="";
  difI.value="bajo"; estI.value="pendiente";
  formTitle.textContent = "Crear Reto"; cancelar.hidden = true;
}
cancelar.addEventListener("click", limpiar);

function getParams(){
  const p = {};
  if (fCat.value.trim()) p.categoria = fCat.value.trim();
  if (fDif.value) p.dificultad = fDif.value;
  if (fEst.value) p.estado = fEst.value;
  return p;
}
btnFiltrar.addEventListener("click", ()=> listar(getParams()));
btnLimpiar.addEventListener("click", ()=>{
  fCat.value=""; fDif.value=""; fEst.value="";
  listar();
});

// inicial
listar();
