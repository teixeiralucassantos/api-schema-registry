# API Schema Registry

Registro de schemas com verificacao automatica de compatibilidade
retroativa a cada nova versao, no estilo do Confluent Schema Registry
usado com Kafka/Avro, para evitar que uma mudanca de contrato quebre
consumidores que ainda esperam o formato antigo.

## Funcionalidades

- `register(subject, fields)`: registra uma nova versao de schema para um
  subject (ex: o nome de um topico de evento ou de um endpoint de API);
  rejeita a versao com `IncompatibleSchemaError` se ela quebrar
  compatibilidade com a versao anterior.
- `is_compatible(subject, fields)`: verifica se um schema seria aceito,
  sem registra-lo (dry-run).
- `get_latest(subject)` / `get_version(subject, n)`: consulta a versao
  mais recente ou uma versao historica especifica.
- `list_versions(subject)`: lista todas as versoes registradas.

## Regras de compatibilidade retroativa aplicadas

1. Um campo obrigatorio da versao anterior nao pode ser removido.
2. O tipo de um campo existente nao pode mudar.
3. Um novo campo so pode ser adicionado como opcional (um campo novo
   obrigatorio invalidaria dados antigos que nao o possuem).
4. Um campo nao pode passar de opcional para obrigatorio (pelo mesmo
   motivo do item 3).
5. Um campo pode passar de obrigatorio para opcional livremente, e um
   campo opcional pode ser removido livremente.

## Problema resolvido / Arquitetura

Em arquiteturas orientadas a eventos ou com multiplos consumidores de uma
mesma API, mudar o formato de uma mensagem sem cuidado pode quebrar
consumidores que ainda nao foram atualizados. Um registro de schemas com
checagem de compatibilidade automatica impede que uma mudanca incompativel
seja publicada, forcando o time a planejar a evolucao do schema (por
exemplo, introduzindo campos novos sempre como opcionais, e so os
tornando obrigatorios numa migracao posterior, coordenada).

`src/schema_registry/registry.py` concentra toda a logica em
`SchemaRegistry`, mantendo o historico completo de versoes de cada
subject em memoria.

## Instalacao

```powershell
pip install -r requirements.txt
```

## Uso

```python
from schema_registry.registry import SchemaRegistry, IncompatibleSchemaError

registry = SchemaRegistry()
registry.register("user-created", {"id": {"field_type": "string"}})

try:
    registry.register("user-created", {"id": {"field_type": "integer"}})
except IncompatibleSchemaError as e:
    print("rejeitado:", e)
```

## Testes

```powershell
pytest -v
```

14 testes cobrindo todas as regras de compatibilidade (adicao/remocao de
campos obrigatorios e opcionais, mudanca de tipo, mudanca de
obrigatoriedade), consulta de versoes historicas e verificacao sem
efeitos colaterais (`is_compatible`).

## Limitacoes conhecidas

- Em memoria, sem persistencia entre reinicios do processo.
- Modelo de tipos simplificado (apenas um rotulo de tipo por campo, sem
  suporte a tipos aninhados/compostos como um schema Avro ou JSON Schema
  completo suportaria).

## Licenca

MIT
