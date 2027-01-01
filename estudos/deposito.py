"""O Depósito inteiro, em tempo de verdade: a dupla pelo programa dela (companheiro.py) e um jogador simples no lugar da pessoa. Não muda o jogo: só mede.

    python3 -m estudos.deposito CLASSE ARMA_DELA ARMA_DA_DUPLA [SEGUNDOS]      # arma: ferro_bruto, ferro_refinado, aco, ou - para a da estrada
    VIDA=2.0 MAO=1.5 python3 -m estudos.deposito mago aco aco                   # experimenta outra força dos bichos de lá

O jogador simples desvia da pancada, levanta quem cai e leva a pancada até uma coluna quando o Rei mira nele. ELA=parada: ela desce e não faz nada.
ELA=gente: erra como quem joga pela primeira vez. Demora a reagir, às vezes não vê a pancada ou a hora de se abrigar, esquece a coluna metade das vezes e bate mais devagar.
Várias ao mesmo tempo num computador lento atrasam a mão de todos."""
import sys,threading,time,math,io,contextlib
import companheiro as c
from cardinal import dupla,masmorra as mm,obras,atributos as at,zona_viva as zv
from cardinal.caminhos import CAMINHOS
from cardinal.servico import Servico,criar_servidor
classe,minha,deles=sys.argv[1:4]; limite=float(sys.argv[4]) if len(sys.argv)>4 else 540.0
import os
mm.VIDA_DAQUI, mm.MAO_DAQUI = float(os.environ.get("VIDA", mm.VIDA_DAQUI)), float(os.environ.get("MAO", mm.MAO_DAQUI))
s=Servico(semente=3,dias=3,n_jogadores=8); srv=criar_servidor(s,'127.0.0.1',0); threading.Thread(target=srv.serve_forever,daemon=True).start()
U='http://127.0.0.1:%d'%srv.server_address[1]; parar=threading.Event(); buf=io.StringIO()
REC={"espada":"espada_curta","cajado":"cajado","arco":"arco","sino":"sino"}
def peca(v,i,rec,mat): v.obras.append(obras.completar({"id":i,"receita":rec,"material":mat,"nota":60,"qualidade":"boa","autor":v.pid,"titulo":"x","trincou":False,"nascenca":i*77,"raridade":"normal"},"normal"))
s.normal_de_teste=(classe,1)
with contextlib.redirect_stdout(buf):
    fs=[threading.Thread(target=c.rodar,args=(U,n,k,parar,None,0,False,None,o),daemon=True) for k,(n,o) in dupla.QUEM.items()]; [f.start() for f in fs]
    eu=s.novo_visitante('aprendiz')['token']; v=s.visitantes[eu]; at.por(v.estrada,at.sugerir(v.estrada,classe)); s._pesar_a_arma(v)
    if minha!="-": peca(v,1,REC[CAMINHOS[classe].na_mao],minha); s.empunhar(eu,1)
    z=s.entrar_na_zona(eu,'campo_aberto'); ini=time.monotonic(); time.sleep(4)
    for n in dupla.NOMES: s.convidar(eu,n)
    time.sleep(3)
    if deles!="-":
        for i,n in enumerate(dupla.NOMES): peca(v,5+i,"espada_curta",deles); s.armar(eu,next(o.pid for o in s.visitantes.values() if o.apelido==n),5+i)
    j=s.zonas_compartilhadas['campo_aberto']['viva'].jogadores[v.pid]; j.pos=j.desejado=mm.BOCA
    z=s.entrar_na_zona(eu,'dungeon'); ini=time.monotonic(); viva=s.zonas_compartilhadas[s.zonas_vivas[z['zona_viva']]['zona']]['viva']; time.sleep(3)
    chao=mm.terreno_da_planta(); pos=list(mm.CHEGADA); barra=z["barra"]; desde=0; marcos={}; quedas={}; import random; rng=random.Random(int(os.environ.get("SEM","5"))); t0=time.monotonic(); r=z["retrato"]; alvo=None; longe=c.de_longe(barra)
    gente=os.environ.get("ELA")=="gente"; visto={}
    def percebe(chave,demora,falha):                    # quando ela se dá conta do aviso; nunca, se falhou
        if not gente: return True
        if chave not in visto: visto[chave]=time.monotonic()+rng.uniform(*demora) if rng.random()>=falha else float("inf")
        return time.monotonic()>=visto[chave]
    while time.monotonic()-t0<limite and not viva.vencida and len([1 for x in viva.jogadores.values() if x.fora_da_luta])<3:
        t=time.monotonic()-ini; ent=[]; m=r["masmorra"]; j=r["jogador"]
        mm.por_colunas(chao,m["colunas"])
        if math.dist(pos,j["pos"])>1.5: pos=list(j["pos"])
        perigo=next((p for p in m["pancadas"] if math.dist(p["pos"],pos)<p["raio"]+.6 and percebe(tuple(p["pos"]),(.4,1.0),.3)),None); mov=None
        caido=next((o for o in r["outros"] if o["caido"] and o["levantavel"]),None)
        vivas=[x for x in r["criaturas"] if x["estado"] not in("morta","voltando")]
        luta=[x for x in vivas if x["estado"]=="combate"]
        rei_=next((x for x in vivas if x["id"]=="rei" and x["estado"]=="combate"),None); de_pe=[k for k,i_ in zip(mm.COLUNAS,m["colunas"]) if i_]
        isca=c.no_salao_do_rei(r,chao,pos,v.pid) if rei_ and rei_["alvo_de"]==v.pid and os.environ.get("ELA")!="parada" else None      # mirou nela: ela leva a pancada à coluna, e continua batendo
        if os.environ.get("ELA")=="parada": luta,vivas,caido,m=[],[],None,{**m,"portas":[{"aberta":False}]*2}
        abrigo=c.onde_se_abrigar(r,pos,None) if os.environ.get("ELA")!="parada" else None
        if abrigo and not percebe(("teto",round(viva.conta_ate,1)),(.8,1.8),.2): abrigo=None
        if isca and not percebe(("isca",int(t/6)),(0,.5),.5): isca=None
        if j["caido"]: pass
        elif abrigo: mov=(abrigo,.3)
        elif perigo: mov=(c.fugir(chao,pos,perigo["pos"]),0)
        elif caido and len(luta)<2:
            if math.dist(pos,caido["pos"])>2.5: mov=(caido["pos"],2.0)
            elif not j["conjurando"]["id"]: ent.append({"tipo":"reanimar","t":t,"alvo":caido["id"]})
        elif luta or vivas:
            x=min(luta or [x for x in vivas if not viva._porta_no_meio(pos,x["pos"])] or [None],key=lambda x:math.dist(pos,x["pos"]) if x else 0)
            if not luta and (100*j["hp"]/j["hp_max"]<85 or any(o["vida"]<.85 for o in r["outros"])): x=None
            placa=None
            if x is None and m["portas"][0]["aberta"] and not m["portas"][1]["aberta"] and not luta: placa=mm.PLACAS[viva.ordem[len(viva.acesas)]] if not viva.portas["medidas"] else None
            if placa:
                if math.dist(pos,placa)>3: mov=(placa,2.6)
                else: ent.append({"tipo":"usar","t":t,"id":viva.ordem[len(viva.acesas)]})
            elif x:
                fica=c.DE_LONGE if longe else 2.2; arte=c.escolher_arte(r,barra,x,pos,rng)
                d=math.dist(pos,x["pos"]); ve=chao.reta(tuple(pos),tuple(x["pos"])) and d<20
                if not j["conjurando"]["id"] and (d>fica+.4 and not(arte and longe) or not ve): mov=(x["pos"],2.2 if not ve else fica); arte=arte if ve else None
                if arte and (not gente or rng.random()<.35): ent.append({**arte,"t":t})
        elif m["portas"][0]["aberta"] and not m["portas"][1]["aberta"]:
            placa=mm.PLACAS[viva.ordem[len(viva.acesas)]]
            if math.dist(pos,placa)>3: mov=(placa,2.6)
            else: ent.append({"tipo":"usar","t":t,"id":viva.ordem[len(viva.acesas)]})
        else: mov=((0.0,78.0),.5)
        if isca and not perigo and not abrigo and math.dist(pos,isca)>.6: mov=(isca,.3)
        if mov: pos=c.andar(chao,pos,mov[0],mov[1]); ent.append({"tipo":"posicao","t":t,"x":pos[0],"z":pos[1]})
        try: r=s.entradas_da_zona(z["zona_viva"],eu,ent,desde)
        except Exception as e: sys.stderr.write(repr(e)+"\n"); break
        for e in r["eventos"]:
            desde=max(desde,e["n"])
            if e["tipo"] in ("conta_caiu","empurrou"): marcos[e["tipo"]]=marcos.get(e["tipo"],0)+1
            if e["tipo"]=="conta_caiu": marcos["fora do abrigo"]=marcos.get("fora do abrigo",0)+len(viva.jogadores)-len(e["seguros"])
            if e["tipo"]=="jogador_caiu": quedas[e["jogador"]]=quedas.get(e["jogador"],0)+1
        for nome,ok in (("sala dos mineiros",viva.portas["minerio"]),("placas",viva.portas["medidas"]),("rei",viva.vencida)):
            if ok and nome not in marcos: marcos[nome]=round(time.monotonic()-t0)
        time.sleep(.12)
    rei=viva.criatura("rei"); parar.set()
print(f"x{mm.VIDA_DAQUI}/{mm.MAO_DAQUI} {classe:12} ela={minha:12} dupla={deles:12} {marcos} colunas caídas {viva.colunas.count(False)} rei com {max(0,rei.vida)/rei.vida_total:.0%} quedas {quedas and sorted(quedas.values())} {'VENCEU' if viva.vencida else 'não venceu'} em {round(time.monotonic()-t0)}s")
