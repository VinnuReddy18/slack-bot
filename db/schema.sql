-- ============================================
-- Slack AI Data Bot — Database Schema
-- ============================================

CREATE DATABASE analytics;

\c analytics

CREATE TABLE IF NOT EXISTS public.sales_daily (
    date        DATE            NOT NULL,
    region      TEXT            NOT NULL,
    category    TEXT            NOT NULL,
    revenue     NUMERIC(12, 2) NOT NULL,
    orders      INTEGER         NOT NULL,
    created_at  TIMESTAMPTZ     NOT NULL DEFAULT now(),
    PRIMARY KEY (date, region, category)
);
