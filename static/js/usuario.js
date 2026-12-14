async function loadUserDashboard(){
 const d=await api('/api/solicitudes/');
 const items=d.items||[];
 document.getElementById('uTotal').textContent=items.length;
 document.getElementById('uPend').textContent=items.filter(x=>x.estado_solicitud==='PENDIENTE DE APROBACIÓN').length;
 document.getElementById('uUso').textContent=items.flatMap(x=>x.items).filter(x=>x.estado==='P').length;
 document.getElementById('uRecent').innerHTML=items.slice(0,5).map(x=>`<tr class="border-t"><td class="p-4 font-bold">#${x.id}</td><td class="p-4">${academicoTexto(x)}</td><td class="p-4">${x.fecha}</td><td class="p-4"><span class="badge ${x.estado_solicitud==='PENDIENTE DE APROBACIÓN'?'bg-amber-50 text-amber-700':'bg-green-50 text-green-700'}">${x.estado_solicitud}</span></td></tr>`).join('');
}
let carrito=[];
let academico=[];
function opciones(placeholder,items,valor,texto){
 return `<option value="">${placeholder}</option>`+items.map(x=>`<option value="${esc(valor(x))}">${esc(texto(x))}</option>`).join('');
}
function carreraSel(){return academico.find(c=>String(c.id)===document.getElementById('carrera').value)}
function semestreSel(){const c=carreraSel();return c&&c.semestres.find(s=>String(s.numero)===document.getElementById('semestre').value)}
function resetSemestre(){
 const sel=document.getElementById('semestre'),c=carreraSel();
 sel.innerHTML=c?opciones('Seleccionar semestre...',c.semestres,s=>s.numero,s=>`${s.numero}° Semestre`):'<option value="">Primero elige una carrera</option>';
 sel.disabled=!c;
 resetAsignatura();
}
function resetAsignatura(){
 const sel=document.getElementById('asignatura'),s=semestreSel();
 sel.innerHTML=s?opciones('Seleccionar asignatura...',s.asignaturas,a=>a.id,a=>a.nombre):'<option value="">Primero elige un semestre</option>';
 sel.disabled=!s;
}
async function initSolicitud(){
 const [ac,cat]=await Promise.all([api('/api/academico/'),api('/api/catalogo/')]);
 academico=ac.carreras||[];
 document.getElementById('carrera').innerHTML=opciones('Seleccionar carrera...',academico,c=>c.id,c=>c.nombre);
 resetSemestre();
 document.getElementById('carrera').addEventListener('change',resetSemestre);   // al cambiar carrera se reinician semestre y asignatura
 document.getElementById('semestre').addEventListener('change',resetAsignatura); // al cambiar semestre se reinicia asignatura
 renderCatalogo(cat.items);
 window.catalogo=cat.items;
 document.getElementById('filtroCategoria').innerHTML='<option value="">Todas las categorías</option>'+cat.categorias.map(c=>`<option value="${c.id_categoria}">${esc(c.nombre_categoria)}</option>`).join('');
 document.getElementById('buscarArticulo').addEventListener('input',filtrarCatalogo);
 document.getElementById('filtroCategoria').addEventListener('change',filtrarCatalogo);
 document.getElementById('solicitudForm').addEventListener('submit',submitSolicitud);
}
function filtrarCatalogo(){
 const q=document.getElementById('buscarArticulo').value.toLowerCase(),c=document.getElementById('filtroCategoria').value;
 renderCatalogo(window.catalogo.filter(x=>x.nombre.toLowerCase().includes(q)&&(!c||String(x.id_categoria)===c)));
}
function renderCatalogo(items){
 document.getElementById('catalogo').innerHTML=items.length?items.map(x=>`<div class="border border-line rounded-2xl p-4 hover:border-red-200 transition"><div class="flex justify-between gap-3"><div><p class="font-bold">${esc(x.nombre)}</p><p class="text-xs text-steel">${esc(x.categoria)} · ${esc(x.lugar)||'Sin ubicación'}</p></div><span class="badge ${x.disponible>0?'bg-green-50 text-green-700':'bg-red-50 text-red-700'}">${x.disponible} disp.</span></div><button ${x.disponible<1?'disabled':''} onclick="addItem(${x.id})" class="btn btn-secondary w-full mt-3 ${x.disponible<1?'opacity-40 cursor-not-allowed':''}">Agregar</button></div>`).join(''):'<p class="text-sm text-steel col-span-full">No hay herramientas que coincidan con la búsqueda.</p>';
}
function addItem(id){
 if(carrito.length>=10)return alert('Máximo 10 ítems.');
 const a=window.catalogo.find(x=>x.id===id); const existing=carrito.find(x=>x.id===id);
 if(existing){ if(existing.cantidad<a.disponible) existing.cantidad++; } else carrito.push({id:a.id,nombre:a.nombre,cantidad:1,max:a.disponible});
 renderCarrito();
}
function renderCarrito(){
 document.getElementById('carrito').innerHTML=carrito.length?carrito.map((x,i)=>`<div class="flex items-center gap-3 border rounded-xl p-3"><div class="flex-1"><b>${esc(x.nombre)}</b><p class="text-xs text-steel">Disponible: ${x.max}</p></div><input type="number" min="1" max="${x.max}" value="${x.cantidad}" onchange="setQty(${i},this.value)" class="input w-24"><button onclick="removeItem(${i})" class="text-inacap font-bold">Eliminar</button></div>`).join(''):'<p class="text-sm text-steel">Aún no agregas herramientas.</p>';
}
function setQty(i,v){carrito[i].cantidad=Math.min(Math.max(1,parseInt(v)||1),carrito[i].max);renderCarrito()}
function removeItem(i){carrito.splice(i,1);renderCarrito()}
async function submitSolicitud(e){
 e.preventDefault();
 const v=id=>document.getElementById(id).value.trim();
 if(!v('carrera'))return alert('Selecciona la carrera.');
 if(!v('semestre'))return alert('Selecciona el semestre.');
 if(!v('asignatura'))return alert('Selecciona la asignatura.');
 if(!v('docente'))return alert('Indica el profesor o docente.');
 if(!carrito.length)return alert('Agrega al menos una herramienta.');
 const btn=document.getElementById('btnEnviar');btn.disabled=true;
 try{
  const d=await api('/api/solicitudes/',{method:'POST',body:JSON.stringify({id_carrera:v('carrera'),semestre:v('semestre'),id_asignatura:v('asignatura'),seccion:v('seccion'),nombre_docente:v('docente'),firma_solicitante:true,items:carrito.map(x=>({id_articulo:x.id,cantidad:x.cantidad}))})});
  const m=document.getElementById('msg');m.className='mt-4 p-3 rounded-xl text-sm bg-green-50 text-green-700';m.textContent=`Solicitud #${d.id_solicitud} enviada correctamente.`;m.classList.remove('hidden');
  carrito=[];renderCarrito();
 }catch(err){alert(err.message)}
 finally{btn.disabled=false}
}
async function loadMisPrestamos(){
 const d=await api('/api/solicitudes/');
 document.getElementById('misPrestamos').innerHTML=d.items.map(x=>`<article class="card p-5"><div class="flex justify-between gap-3"><div><p class="text-xs text-steel">Solicitud #${x.id}</p><h2 class="font-extrabold mt-1">${esc(x.asignatura)}</h2></div><span class="badge ${x.estado_solicitud==='PENDIENTE DE APROBACIÓN'?'bg-amber-50 text-amber-700':'bg-green-50 text-green-700'}">${x.estado_solicitud}</span></div><dl class="text-sm mt-3 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1"><dt class="text-steel">Carrera</dt><dd class="font-semibold">${esc(x.carrera)||'—'}</dd><dt class="text-steel">Semestre</dt><dd class="font-semibold">${x.semestre?x.semestre+'° Semestre':'—'}</dd><dt class="text-steel">Asignatura</dt><dd class="font-semibold">${esc(x.asignatura)}</dd><dt class="text-steel">Sección</dt><dd class="font-semibold">${esc(x.seccion)||'—'}</dd><dt class="text-steel">Docente</dt><dd class="font-semibold">${esc(x.docente)}</dd></dl><div class="mt-4 space-y-2">${x.items.map(i=>`<div class="flex justify-between border rounded-xl p-3"><span>${i.nombre} × ${i.cantidad}</span>${badgeEstado(i.estado)}</div>`).join('')}</div></article>`).join('')||'<p class="text-steel">No hay solicitudes.</p>';
}
