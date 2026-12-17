"""Console do Admin: o Cardinal propõe, o Admin decide.

Só aqui existe acesso de escrita ao Catálogo. Toda decisão é versionada,
auditada e reversível. Propostas de risco alto exigem aprovação reforçada
(mais de um Admin, conforme a Constituição).
"""

from __future__ import annotations

from typing import Optional

from .auditoria import Auditoria
from .catalogo import Catalogo, ConflitoDeVersao, aplicar_diffs
from .constituicao import CONSTITUICAO, Constituicao
from .modelos import Proposta


class ErroDeGovernanca(Exception):
    pass


class Admin:
    def __init__(self, catalogo: Catalogo, auditoria: Auditoria,
                 constituicao: Constituicao = CONSTITUICAO,
                 auto_aprovar_baixo_risco: bool = False) -> None:
        self._catalogo = catalogo
        self._aud = auditoria
        self.c = constituicao
        self.auto_aprovar_baixo_risco = auto_aprovar_baixo_risco
        self.propostas: dict[int, Proposta] = {}

    # --- entrada --------------------------------------------------------
    def submeter(self, p: Proposta) -> Proposta:
        p.violacoes = self.c.validar_proposta(p.alvo_tipo, p.diffs, p.alvo_chave)
        p.risco = self.c.classificar_risco(p.alvo_tipo, p.diffs)
        if p.violacoes:
            p.estado = "bloqueada"
        self.propostas[p.id] = p
        self._aud.registrar(p.criada_em, "cardinal", "proposta_criada",
                            {"id": p.id, "alvo": p.alvo_chave, "risco": p.risco,
                             "estado": p.estado, "violacoes": p.violacoes})
        if p.estado == "pendente" and self.auto_aprovar_baixo_risco and p.risco == "baixo":
            self.aprovar(p.id, "auto-baixo-risco", p.criada_em, "aprovação automática (baixo risco)")
        return p

    def pendentes(self) -> list[Proposta]:
        return [p for p in self.propostas.values() if p.estado == "pendente"]

    def _pendente(self, pid: int) -> Proposta:
        p = self.propostas[pid]
        if p.estado != "pendente":
            raise ErroDeGovernanca(f"proposta #{pid} está '{p.estado}', não 'pendente'")
        return p

    # --- decisões -------------------------------------------------------
    def aprovar(self, pid: int, admin_id: str, dia: int, nota: str = "") -> Proposta:
        p = self._pendente(pid)
        if any(a["admin"] == admin_id for a in p.aprovacoes):
            raise ErroDeGovernanca(f"{admin_id} já aprovou a proposta #{pid}")
        p.aprovacoes.append({"admin": admin_id, "dia": dia, "nota": nota})
        self._aud.registrar(dia, admin_id, "aprovacao_registrada", {"id": pid, "nota": nota})
        if len(p.aprovacoes) < self.c.aprovacoes_necessarias(p.risco):
            return p  # aguarda a aprovação reforçada
        return self._aplicar(p, dia)

    def _aplicar(self, p: Proposta, dia: int) -> Proposta:
        autores = ",".join(a["admin"] for a in p.aprovacoes)
        try:
            if self._catalogo.versao(p.alvo_chave) != p.versao_base:
                raise ConflitoDeVersao("o alvo mudou desde que a proposta foi feita")
            novo = aplicar_diffs(self._catalogo.atual(p.alvo_chave), p.diffs)
        except ConflitoDeVersao as e:
            p.estado, p.decidida_em, p.nota = "rejeitada", dia, f"obsoleta: {e}"
            self._aud.registrar(dia, "sistema", "proposta_obsoleta", {"id": p.id, "erro": str(e)})
            return p
        p.versao_anterior = p.versao_base
        p.versao_aplicada = self._catalogo.publicar(
            p.alvo_chave, novo, autor=autores, motivo=f"proposta #{p.id}: {p.motivo}", dia=dia)
        p.estado, p.decidida_em = "aprovada", dia
        self._aud.registrar(dia, autores, "proposta_aplicada",
                            {"id": p.id, "alvo": p.alvo_chave,
                             "de_versao": p.versao_anterior, "para_versao": p.versao_aplicada})
        return p

    def rejeitar(self, pid: int, admin_id: str, dia: int, nota: str = "") -> Proposta:
        p = self._pendente(pid)
        p.estado, p.decidida_em, p.nota = "rejeitada", dia, nota
        self._aud.registrar(dia, admin_id, "proposta_rejeitada", {"id": pid, "nota": nota})
        return p

    def reverter(self, pid: int, admin_id: str, dia: int, nota: str = "") -> Proposta:
        p = self.propostas[pid]
        if p.estado != "aprovada" or p.versao_anterior is None:
            raise ErroDeGovernanca(f"só propostas aprovadas podem ser revertidas (#{pid}: {p.estado})")
        nova = self._catalogo.reverter(p.alvo_chave, p.versao_anterior, admin_id, dia)
        p.estado, p.nota = "revertida", nota
        self._aud.registrar(dia, admin_id, "proposta_revertida",
                            {"id": pid, "alvo": p.alvo_chave, "nova_versao": nova, "nota": nota})
        return p

    def proposta(self, pid: int) -> Optional[Proposta]:
        return self.propostas.get(pid)
