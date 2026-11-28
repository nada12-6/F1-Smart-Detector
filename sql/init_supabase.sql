-- F1 Smart Predictor
-- Initialisation de la base vectorielle RAG
-- Embedding model : all-MiniLM-L6-v2
-- Dimension : 384


-- STEP 1 : Enable pgvector
CREATE EXTENSION IF NOT EXISTS vector;


-- STEP 2 : Create document_chunks table
CREATE TABLE IF NOT EXISTS public.document_chunks (
    chunk_id TEXT PRIMARY KEY,
    text TEXT NOT NULL,
    source TEXT NOT NULL,
    page_number INTEGER NOT NULL,
    season INTEGER NOT NULL,
    version TEXT NOT NULL,
    publication_date DATE,
    content_type TEXT NOT NULL,
    embedding VECTOR(384) NOT NULL,
    CHECK (page_number > 0),
    CHECK (content_type IN ('text', 'table'))
);

-- STEP 3 : Vector similarity search
CREATE OR REPLACE FUNCTION public.match_chunks (query_embedding VECTOR(384),match_count INT DEFAULT 6,min_similarity FLOAT DEFAULT 0.0)
RETURNS TABLE (
    chunk_id TEXT,
    source TEXT,
    text TEXT,
    page_number INTEGER,
    season INTEGER,
    version TEXT,
    publication_date DATE,
    content_type TEXT,
    similarity FLOAT
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    SELECT
        dc.chunk_id,
        dc.source,
        dc.text,
        dc.page_number,
        dc.season,
        dc.version,
        dc.publication_date,
        dc.content_type,
        1 - (dc.embedding <=> query_embedding) AS similarity
    FROM public.document_chunks dc
    WHERE 1 - (dc.embedding <=> query_embedding)
          >= min_similarity
    ORDER BY dc.embedding <=> query_embedding
    LIMIT match_count;
END;
$$;


-- STEP 4 : Database statistics
CREATE OR REPLACE FUNCTION public.get_chunk_stats()
RETURNS TABLE (
    total_chunks BIGINT,
    unique_sources BIGINT
)
LANGUAGE sql
AS $$
    SELECT
        COUNT(*),
        COUNT(DISTINCT source)
    FROM public.document_chunks;
$$;


-- STEP 5 : Security

ALTER TABLE public.document_chunks
ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.document_chunks
FROM PUBLIC, anon, authenticated;

GRANT SELECT, INSERT, UPDATE, DELETE
ON TABLE public.document_chunks
TO service_role;

REVOKE EXECUTE ON FUNCTION
public.match_chunks(vector, int, float)
FROM PUBLIC, anon, authenticated;

GRANT EXECUTE ON FUNCTION
public.match_chunks(vector, int, float)
TO service_role;

REVOKE EXECUTE ON FUNCTION
public.get_chunk_stats()
FROM PUBLIC, anon, authenticated;

GRANT EXECUTE ON FUNCTION
public.get_chunk_stats()
TO service_role;


-- STEP 6 : Verification
SELECT * FROM public.get_chunk_stats();