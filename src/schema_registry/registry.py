from dataclasses import dataclass, field
from typing import Dict, List, Optional


class IncompatibleSchemaError(Exception):
    pass


class SubjectNotFoundError(Exception):
    pass


class VersionNotFoundError(Exception):
    pass


@dataclass
class FieldSpec:
    field_type: str
    required: bool = True


@dataclass
class SchemaVersion:
    version: int
    fields: Dict[str, FieldSpec]


class SchemaRegistry:
    """Registro de schemas de API/mensagens com verificacao de
    compatibilidade retroativa (backward compatibility) a cada nova
    versao, no estilo do Confluent Schema Registry usado com Kafka/Avro.

    Um novo schema so e aceito para um subject existente se for
    retrocompativel com a versao mais recente: consumidores que ainda
    esperam o schema antigo devem continuar funcionando com dados no novo
    formato. As regras aplicadas sao:

    1. Nao pode remover um campo que era obrigatorio na versao anterior
       (um consumidor antigo esperaria encontra-lo sempre).
    2. Nao pode mudar o tipo de um campo que ja existia.
    3. Nao pode adicionar um novo campo obrigatorio (dados antigos, sem
       esse campo, se tornariam invalidos para quem valida contra o novo
       schema) -- novos campos so podem ser opcionais.
    4. Tornar um campo opcional obrigatorio e incompativel (dados antigos
       sem o campo se tornariam invalidos).
    """

    def __init__(self):
        self._subjects: Dict[str, List[SchemaVersion]] = {}

    def register(self, subject: str, fields: Dict[str, dict]) -> int:
        new_fields = {name: FieldSpec(**spec) for name, spec in fields.items()}
        versions = self._subjects.setdefault(subject, [])

        if versions:
            latest = versions[-1]
            self._check_backward_compatible(latest.fields, new_fields)
            next_version = latest.version + 1
        else:
            next_version = 1

        versions.append(SchemaVersion(version=next_version, fields=new_fields))
        return next_version

    def _check_backward_compatible(self, old_fields: Dict[str, FieldSpec], new_fields: Dict[str, FieldSpec]) -> None:
        for name, old_spec in old_fields.items():
            if old_spec.required and name not in new_fields:
                raise IncompatibleSchemaError(f"campo obrigatorio '{name}' foi removido")
            if name in new_fields and new_fields[name].field_type != old_spec.field_type:
                raise IncompatibleSchemaError(
                    f"tipo do campo '{name}' mudou de '{old_spec.field_type}' para '{new_fields[name].field_type}'"
                )
            if name in new_fields and new_fields[name].required and not old_spec.required:
                raise IncompatibleSchemaError(f"campo '{name}' passou de opcional para obrigatorio")

        for name, new_spec in new_fields.items():
            if name not in old_fields and new_spec.required:
                raise IncompatibleSchemaError(f"novo campo obrigatorio '{name}' adicionado sem compatibilidade")

    def get_latest(self, subject: str) -> SchemaVersion:
        versions = self._subjects.get(subject)
        if not versions:
            raise SubjectNotFoundError(f"subject desconhecido: '{subject}'")
        return versions[-1]

    def get_version(self, subject: str, version: int) -> SchemaVersion:
        versions = self._subjects.get(subject)
        if not versions:
            raise SubjectNotFoundError(f"subject desconhecido: '{subject}'")
        for v in versions:
            if v.version == version:
                return v
        raise VersionNotFoundError(f"versao {version} nao encontrada para subject '{subject}'")

    def list_versions(self, subject: str) -> List[int]:
        versions = self._subjects.get(subject)
        if not versions:
            raise SubjectNotFoundError(f"subject desconhecido: '{subject}'")
        return [v.version for v in versions]

    def is_compatible(self, subject: str, fields: Dict[str, dict]) -> bool:
        versions = self._subjects.get(subject)
        if not versions:
            return True
        new_fields = {name: FieldSpec(**spec) for name, spec in fields.items()}
        try:
            self._check_backward_compatible(versions[-1].fields, new_fields)
            return True
        except IncompatibleSchemaError:
            return False
