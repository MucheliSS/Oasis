"""Dialect-level checks that do not require a live PostgreSQL or Azure SQL DB."""

import json

from sqlalchemy.dialects import mssql, postgresql, sqlite
from sqlalchemy.schema import CreateTable

from app.db_types import AzureSqlVector
from app.knowledge.embeddings import _similarity_search_statement
from app.models.knowledge import KnowledgeChunk


def test_knowledge_chunk_ddl_compiles_for_postgresql():
    ddl = str(CreateTable(KnowledgeChunk.__table__).compile(dialect=postgresql.dialect()))

    assert "UUID" in ddl
    assert "VECTOR(1536)" in ddl.upper()


def test_knowledge_chunk_ddl_compiles_for_azure_sql():
    ddl = str(CreateTable(KnowledgeChunk.__table__).compile(dialect=mssql.dialect()))

    assert "UNIQUEIDENTIFIER" in ddl
    assert "VECTOR(1536)" in ddl
    assert "NVARCHAR(max)" in ddl


def test_knowledge_chunk_ddl_compiles_for_sqlite_tests():
    ddl = str(CreateTable(KnowledgeChunk.__table__).compile(dialect=sqlite.dialect()))

    assert "JSON" in ddl


def test_similarity_search_uses_native_azure_sql_function():
    sql = str(_similarity_search_statement("mssql"))

    assert "VECTOR_DISTANCE" in sql
    assert "uniqueidentifier" in sql
    assert "TOP (:top_k)" in sql


def test_similarity_search_retains_pgvector_operator():
    sql = str(_similarity_search_statement("postgresql"))

    assert "<=>" in sql
    assert "LIMIT :top_k" in sql


def test_azure_vector_serializes_to_json_array():
    processor = AzureSqlVector(3).bind_processor(mssql.dialect())

    assert json.loads(processor([0.1, 0.2, 0.3])) == [0.1, 0.2, 0.3]
