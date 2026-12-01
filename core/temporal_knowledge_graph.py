"""
==============================================================================
Graphiti: Temporal Knowledge Graph Memory Engine
Inspirado en Graphiti (Zep) para Agentes Cuantitativos Autónomos
==============================================================================
A diferencia de un buffer plano o un vector store estático:
1. Almacena entidades y relaciones con ventanas de validez temporal (validity windows).
2. Detección y resolución activa de contradicciones: Cuando un hecho nuevo y
   autoritativo contradice un hecho previo, invalida automáticamente la relación
   anterior (invalidated_at = now) en lugar de esperar a que decaiga lentamente.
3. Propagación causal multi-cluster: Conecta eventos entre clusters temáticos
   (ej. WEATHER -> COMMODITIES -> MACRO -> POLYMARKET).
4. Cero dependencias externas y optimizado para RAM ultrabaja en SBCs (Orange Pi 5).
==============================================================================
"""

import time
import uuid
import logging
from typing import Dict, List, Any, Optional, Set, Tuple

logger = logging.getLogger("GraphitiTKG")


class TemporalFact:
    """Representa un hecho o relación en el grafo de conocimiento temporal."""
    __slots__ = (
        'fact_id', 'subject', 'predicate', 'target', 'bias',
        'confidence', 'cluster', 'valid_from', 'valid_to',
        'invalidated_at', 'invalidated_by', 'meta'
    )

    def __init__(
        self,
        subject: str,
        predicate: str,
        target: str,
        bias: float,
        confidence: float,
        cluster: str,
        fact_id: Optional[str] = None,
        valid_from: Optional[float] = None,
        valid_to: Optional[float] = None,
        meta: Optional[dict] = None
    ):
        self.fact_id = fact_id or str(uuid.uuid4())[:8]
        self.subject = subject.upper()
        self.predicate = predicate.upper()
        self.target = target.upper()
        self.bias = round(float(bias), 3)
        self.confidence = round(float(confidence), 3)
        self.cluster = cluster.upper()
        self.valid_from = valid_from if valid_from is not None else time.time()
        self.valid_to = valid_to  # None = indefinido hasta invalidación explícita
        self.invalidated_at: Optional[float] = None
        self.invalidated_by: Optional[str] = None
        self.meta = meta or {}

    def is_currently_valid(self, now: Optional[float] = None) -> bool:
        """Determina si el hecho sigue vigente en el tiempo actual."""
        if self.invalidated_at is not None:
            return False
        current = now if now is not None else time.time()
        if current < self.valid_from:
            return False
        if self.valid_to is not None and current > self.valid_to:
            return False
        return True

    def invalidate(self, invalidating_fact_id: str, timestamp: Optional[float] = None):
        """Invalida este hecho al ser superado por una evidencia contradictoria."""
        self.invalidated_at = timestamp if timestamp is not None else time.time()
        self.invalidated_by = invalidating_fact_id

    def to_dict(self) -> Dict[str, Any]:
        return {
            "fact_id": self.fact_id,
            "subject": self.subject,
            "predicate": self.predicate,
            "target": self.target,
            "bias": self.bias,
            "confidence": self.confidence,
            "cluster": self.cluster,
            "valid_from": self.valid_from,
            "valid_to": self.valid_to,
            "is_valid": self.is_currently_valid(),
            "invalidated_at": self.invalidated_at,
            "invalidated_by": self.invalidated_by,
            "meta": self.meta
        }


class TemporalKnowledgeGraph:
    """
    Grafo de Conocimiento Temporal (Graphiti) para SWARM_BOT.
    Mantiene entidades, hechos temporales y cadenas causales dinámicas.
    """

    def __init__(self, max_facts: int = 1000, invalidation_conflict_threshold: float = 0.65):
        self.max_facts = max_facts
        self.conflict_threshold = invalidation_conflict_threshold
        self.facts: Dict[str, TemporalFact] = {}
        # Índices para búsquedas O(1)
        self.entity_index: Dict[str, List[str]] = {}  # entity -> list of fact_ids
        self.cluster_index: Dict[str, List[str]] = {} # cluster -> list of fact_ids
        # Grafo de adyacencia para propagación causal (subject -> set of targets)
        self.causal_edges: Dict[str, Set[str]] = {}

    def add_causal_link(self, from_entity: str, to_entity: str):
        """Registra una relación de causalidad conocida entre dos dominios/entidades."""
        src = from_entity.upper()
        dst = to_entity.upper()
        if src not in self.causal_edges:
            self.causal_edges[src] = set()
        self.causal_edges[src].add(dst)

    def ingest_fact(
        self,
        subject: str,
        predicate: str,
        target: str,
        bias: float,
        confidence: float,
        cluster: str,
        now: Optional[float] = None,
        meta: Optional[dict] = None
    ) -> Tuple[TemporalFact, List[str]]:
        """
        Ingesta un nuevo hecho temporal.
        Detecta contradicciones con hechos previos:
        Si existe un hecho activo sobre el mismo (subject, predicate) con dirección opuesta
        (bias contrario significativo), invalida inmediatamente el hecho previo.
        Retorna (nuevo_hecho, lista_de_fact_ids_invalidados).
        """
        current_time = now if now is not None else time.time()
        new_fact = TemporalFact(
            subject=subject,
            predicate=predicate,
            target=target,
            bias=bias,
            confidence=confidence,
            cluster=cluster,
            valid_from=current_time,
            meta=meta
        )

        invalidated_ids: List[str] = []

        # Comprobar contradicciones activas en la misma entidad y predicado
        subj_upper = new_fact.subject
        pred_upper = new_fact.predicate

        if subj_upper in self.entity_index:
            for existing_id in self.entity_index[subj_upper]:
                existing_fact = self.facts.get(existing_id)
                if existing_fact and existing_fact.is_currently_valid(current_time):
                    if existing_fact.predicate == pred_upper:
                        # Si las direcciones del sesgo son marcadamente opuestas (+ vs -)
                        direction_conflict = (existing_fact.bias * new_fact.bias) < -0.05
                        bias_delta = abs(existing_fact.bias - new_fact.bias)

                        if direction_conflict or (bias_delta >= self.conflict_threshold and new_fact.confidence >= existing_fact.confidence):
                            existing_fact.invalidate(new_fact.fact_id, timestamp=current_time)
                            invalidated_ids.append(existing_id)
                            logger.info(
                                f"[Graphiti TKG] Hecho {existing_id} ({existing_fact.subject} {existing_fact.predicate} bias={existing_fact.bias}) "
                                f"INVALIDADO por nuevo hecho {new_fact.fact_id} (bias={new_fact.bias}, conf={new_fact.confidence})"
                            )

        # Registrar el nuevo hecho
        self.facts[new_fact.fact_id] = new_fact

        # Actualizar índice por entidad
        for entity in (new_fact.subject, new_fact.target):
            if entity not in self.entity_index:
                self.entity_index[entity] = []
            self.entity_index[entity].append(new_fact.fact_id)

        # Actualizar índice por cluster
        clust_upper = new_fact.cluster
        if clust_upper not in self.cluster_index:
            self.cluster_index[clust_upper] = []
        self.cluster_index[clust_upper].append(new_fact.fact_id)

        # Control de desbordamiento (LRU ligero sobre hechos invalidados)
        if len(self.facts) > self.max_facts:
            self._prune_stale_facts()

        return new_fact, invalidated_ids

    def get_active_facts(self, cluster: Optional[str] = None, now: Optional[float] = None) -> List[TemporalFact]:
        """Recupera todos los hechos actualmente válidos (no invalidados)."""
        current_time = now if now is not None else time.time()
        if cluster:
            c_upper = cluster.upper()
            fact_ids = self.cluster_index.get(c_upper, [])
            return [self.facts[fid] for fid in fact_ids if fid in self.facts and self.facts[fid].is_currently_valid(current_time)]
        return [f for f in self.facts.values() if f.is_currently_valid(current_time)]

    def get_entity_context(self, entity: str, now: Optional[float] = None) -> Dict[str, Any]:
        """Obtiene el contexto consolidado de una entidad (hechos válidos e historial)."""
        e_upper = entity.upper()
        current_time = now if now is not None else time.time()
        fact_ids = self.entity_index.get(e_upper, [])
        active = []
        invalidated = []

        for fid in fact_ids:
            f = self.facts.get(fid)
            if not f:
                continue
            if f.is_currently_valid(current_time):
                active.append(f)
            else:
                invalidated.append(f)

        return {
            "entity": e_upper,
            "active_facts_count": len(active),
            "invalidated_facts_count": len(invalidated),
            "active_facts": [f.to_dict() for f in active],
            "recent_invalidations": [f.to_dict() for f in invalidated[-5:]]
        }

    def propagate_causal_bias(self, source_cluster: str, now: Optional[float] = None) -> Dict[str, float]:
        """
        Propaga el sesgo de hechos activos a lo largo del grafo causal hacia otros clusters/entidades.
        Permite que un shock en CLIMA o LEGAL afecte el sesgo esperado en MACRO o POLYMARKET.
        """
        active_facts = self.get_active_facts(cluster=source_cluster, now=now)
        if not active_facts:
            return {}

        avg_source_bias = sum(f.bias * f.confidence for f in active_facts) / sum(f.confidence for f in active_facts)
        propagated: Dict[str, float] = {}

        src_upper = source_cluster.upper()
        targets = self.causal_edges.get(src_upper, set())
        for tgt in targets:
            # Factor de atenuación causal (75% por salto)
            propagated[tgt] = round(avg_source_bias * 0.75, 3)

        return propagated

    def _prune_stale_facts(self):
        """Elimina hechos antiguos invalidados si la memoria supera max_facts."""
        sorted_keys = sorted(
            self.facts.keys(),
            key=lambda k: (self.facts[k].is_currently_valid(), self.facts[k].valid_from)
        )
        to_remove = sorted_keys[: len(self.facts) - self.max_facts]
        for fid in to_remove:
            fact = self.facts.pop(fid, None)
            if fact:
                if fact.subject in self.entity_index:
                    self.entity_index[fact.subject] = [i for i in self.entity_index[fact.subject] if i != fid]
                if fact.target in self.entity_index:
                    self.entity_index[fact.target] = [i for i in self.entity_index[fact.target] if i != fid]
                if fact.cluster in self.cluster_index:
                    self.cluster_index[fact.cluster] = [i for i in self.cluster_index[fact.cluster] if i != fid]

    def to_summary(self) -> Dict[str, Any]:
        """Resumen rápido para telemetría y dashboard."""
        now = time.time()
        active = [f for f in self.facts.values() if f.is_currently_valid(now)]
        invalidated = [f for f in self.facts.values() if not f.is_currently_valid(now)]
        return {
            "total_facts": len(self.facts),
            "active_facts": len(active),
            "invalidated_facts": len(invalidated),
            "entities_tracked": len(self.entity_index),
            "clusters_tracked": len(self.cluster_index),
            "recent_events": [f.to_dict() for f in active[-4:]]
        }
