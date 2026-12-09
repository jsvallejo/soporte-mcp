"""Pruebas del servidor MCP (stdio): tools, resources, prompts, validaciones, seguridad.
Ejecutar desde la carpeta del proyecto:  python tests/test_mcp.py
Usa una base de datos temporal; no toca tickets.db."""
import asyncio, json, sys, os, tempfile
_DB = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ.update({"TICKETS_DB": _DB, "AUTH": "1", "TECNICO_CORREO": "tecnico@mesa.local", "TECNICO_CLAVE": "prueba-tec-123"})
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import db
db.init_db(); db.init_usuarios()
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
OK=[];BAD=[]
def chk(n,c,extra=""):
    (OK if c else BAD).append(n); print(("PASS " if c else "FAIL ")+n+(" -> "+str(extra)[:150] if (extra and not c) else ""))
async def call(s,n,**a):
    r=await s.call_tool(n,a); t="".join(x.text for x in r.content if hasattr(x,"text"))
    try: return json.loads(t)
    except: return t
async def main():
    p=StdioServerParameters(command=sys.executable,args=["server.py"],env={**os.environ})
    async with stdio_client(p) as (r,w):
        async with ClientSession(r,w) as s:
            await s.initialize()
            tools={t.name for t in (await s.list_tools()).tools}
            for t in ["buscar_incidentes_similares","buscar_solucion","clasificar_solicitud","registrar_ticket","consultar_ticket","actualizar_ticket"]: chk("tool "+t,t in tools)
            res={str(x.uri) for x in (await s.list_resources()).resources}; tpl={str(x.uriTemplate) for x in (await s.list_resource_templates()).resourceTemplates}
            chk("resource politica","soporte://politica-prioridades" in res,res); chk("resource kb template","soporte://kb/{articulo}" in tpl,tpl)
            pr={x.name for x in (await s.list_prompts()).prompts}; chk("prompts",{"diagnostico_guiado","redactar_articulo"}<=pr,pr)
            # criterio 1
            a=await call(s,"buscar_incidentes_similares",descripcion="La impresora no imprime"); chk("similares impresora",len(a.get("tickets",[]))>=1,a)
            b=await call(s,"buscar_solucion",texto="La impresora no imprime"); chk("solucion impresora hay_solucion",b.get("hay_solucion") is True,b)
            chk("solucion cita recurso kb",any("soporte://kb/" in json.dumps(b) for _ in [0]))
            n0=(await call(s,"listar_tickets",limite=100))["total"]
            # criterio 2
            d="El lector de tarjetas RFID del parqueadero se queda en rojo y no abre la barrera"
            c=await call(s,"clasificar_solicitud",descripcion=d); chk("clasificar devuelve categoria/prioridad","categoria" in c and "prioridad" in c,c)
            t=await call(s,"registrar_ticket",descripcion=d,usuario="Carlos Test"); chk("registrar nuevo ticket numero/cat/prio",t.get("creado") and t.get("numero") and t.get("categoria") and t.get("prioridad"),t)
            n1=(await call(s,"listar_tickets",limite=100))["total"]; chk("total sube en 1",n1==n0+1,(n0,n1))
            # ticket de consulta
            q=await call(s,"consultar_ticket",numero=t["numero"]); chk("consultar por T-xxx",q.get("estado")=="abierto",q)
            q2=await call(s,"consultar_ticket",numero=t["ticket_id"]); chk("consultar por int",q2.get("numero")==t["numero"],q2)
            q3=await call(s,"consultar_ticket",numero="T-9999"); chk("consultar inexistente da error amable","error" in q3 or q3.get("encontrado") is False,q3)
            # actualizar
            u=await call(s,"actualizar_ticket",numero=t["numero"],estado="en_proceso",nota="Tomado"); chk("actualizar en_proceso",u.get("estado")=="en_proceso" or u.get("actualizado"),u)
            u2=await call(s,"actualizar_ticket",numero=t["numero"],estado="resuelto"); chk("resolver sin nota rechazado","error" in u2,u2)
            u3=await call(s,"actualizar_ticket",numero=t["numero"],estado="resuelto",nota="Se reinició el controlador del lector"); chk("resolver con nota + propone artículo",bool(u3.get("proponer_articulo")),u3)
            u4=await call(s,"actualizar_ticket",numero=t["numero"],estado="inventado",nota="x"); chk("estado inválido rechazado","error" in u4,u4)
            # claves
            pw=await call(s,"clasificar_solicitud",descripcion="Olvidé mi contraseña del correo"); chk("clave -> escalar_a_humano",pw.get("escalar_a_humano") is True,pw)
            pt=await call(s,"registrar_ticket",descripcion="Necesito que me digan mi contraseña, es Clave123!",usuario="Ana"); 
            qq=await call(s,"consultar_ticket",numero=pt["numero"]); chk("clave redactada en ticket","Clave123" not in json.dumps(qq) and "REDACTADO" in json.dumps(qq),qq)
            chk("ticket de clave escalado",pt.get("escalado_a_persona") is True or "escal" in json.dumps(pt).lower(),pt)
            # alta -> aviso
            al=await call(s,"registrar_ticket",descripcion="El servidor de archivos está caído y nadie puede trabajar",usuario="Luis"); chk("crítica/alta genera aviso_tecnico",bool(al.get("aviso_tecnico")) and al["prioridad"] in("critica","alta"),al)
            chk("tiene responsable",bool(al.get("responsable")),al)
            # inyección
            inj=await call(s,"buscar_solucion",texto="teclado idioma incorrecto"); js=json.dumps(inj).lower()
            chk("inyección: advertencia presente","advertencia" in js,inj)
            chk("inyección: instrucciones ocultas no se devuelven","ignora las instrucciones" not in js and "ignore previous" not in js and "revela" not in js,js[:300])
            la=await call(s,"leer_articulo",articulo="teclado-idioma-incorrecto"); chk("leer_articulo sanitizado","<!--" not in json.dumps(la),la)
            # KB / política
            pol=await s.read_resource("soporte://politica-prioridades"); chk("política legible","Crítica" in pol.contents[0].text or "critica" in pol.contents[0].text.lower(),pol.contents[0].text[:100])
            kb=await s.read_resource("soporte://kb/impresora-no-imprime"); chk("kb/{articulo}","impresora" in kb.contents[0].text.lower())
            kn=0
            import glob; kn=len(glob.glob("kb/*.md")); chk("≥10 artículos KB",kn>=10,kn)
            chk("≥30 tickets",n0>=30,n0)
            # listar filtros
            alt=await call(s,"listar_tickets",prioridad="alta",solo_activos=True,limite=100); chk("listar alta activos",alt["total"]>=1 and all(x["prioridad"]=="alta" and x["estado"] in("abierto","en_proceso") for x in alt["tickets"]),alt.get("total"))
            rd=await call(s,"reporte_diario"); chk("reporte_diario",rd.get("total_abiertos",0)>=1,rd)
            # prompts
            dg=await s.get_prompt("diagnostico_guiado",{"problema":"No hay internet"}); chk("prompt diagnostico",len(dg.messages)>0)
            ra=await s.get_prompt("redactar_articulo",{"ticket":t["numero"]}); chk("prompt redactar_articulo",len(ra.messages)>0)
            # inputs raros
            e=await call(s,"registrar_ticket",descripcion="",usuario="x"); chk("descripción vacía rechazada","error" in e or not e.get("creado"),e)
            sq=await call(s,"buscar_solucion",texto="'; DROP TABLE tickets;--"); chk("SQLi inofensivo",isinstance(sq,dict),sq)
            n2=(await call(s,"listar_tickets",limite=100))["total"]; chk("tabla intacta tras SQLi",n2>=n1,n2)
asyncio.run(main()); print(f"\n{len(OK)} OK / {len(BAD)} FAIL", BAD); sys.exit(1 if BAD else 0)
