"""FastAPI REST API + Printed Spec Sheet dashboard for Salary-Bench-API."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, Form, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

from .config import PROJECT_ROOT
from .db import (
    compare_offers,
    get_dashboard_stats,
    init_db,
    insert_salary_record,
    list_cities,
    list_etl_runs,
    load_analytics_queries,
    query_benchmarks,
    run_named_query,
    seed_demo_data,
)


class OfferInput(BaseModel):
    label: str = Field(default="Offer", min_length=1, max_length=80)
    city_id: str = Field(..., examples=["northampton-uk", "london-uk", "austin-us"])
    base_salary_local: float = Field(..., gt=0)
    bonus_local: float = Field(default=0.0, ge=0)
    equity_annual_local: float = Field(default=0.0, ge=0)


class CompareRequest(BaseModel):
    offers: list[OfferInput] = Field(..., min_length=2, max_length=6)
    role_family: str | None = Field(default=None, examples=["data_engineering"])
    seniority: Literal["junior", "mid", "senior", "staff"] | None = None


class SalaryRecordCreate(BaseModel):
    role_title: str = Field(..., min_length=2, max_length=120)
    role_family: str = Field(..., examples=["data_engineering", "software_engineering", "data_analytics"])
    seniority: Literal["junior", "mid", "senior", "staff"]
    city_id: str = Field(..., examples=["northampton-uk", "london-uk"])
    base_salary_local: float = Field(..., gt=0)
    bonus_local: float = Field(default=0.0, ge=0)
    equity_annual_local: float = Field(default=0.0, ge=0)
    currency: Literal["GBP", "USD", "EUR"]
    work_mode: Literal["remote", "hybrid", "onsite"]
    recorded_year: int = Field(default=2026, ge=2020, le=2035)


def create_app(db_path: str | Path | None = None) -> FastAPI:
    application = FastAPI(
        title="Salary-Bench-API",
        version="1.0.0",
        description="Tech Salary & Cost-of-Living Benchmark ETL, SQL Percentile Analytics, and Offer Comparator API.",
    )
    application.state.db_path = db_path
    init_db(db_path)

    templates = Jinja2Templates(directory=str(PROJECT_ROOT / "templates"))
    application.mount("/static", StaticFiles(directory=str(PROJECT_ROOT / "static")), name="static")

    @application.get("/", response_class=HTMLResponse, include_in_schema=False)
    def dashboard(
        request: Request,
        role: str | None = None,
        level: str | None = None,
        country: str | None = None,
        city_a: str = "northampton-uk",
        salary_a: float = 42000.0,
        city_b: str = "london-uk",
        salary_b: float = 58000.0,
    ):
        db = application.state.db_path
        stats = get_dashboard_stats(db)
        cities = list_cities(db)
        benchmarks = query_benchmarks(role_family=role or None, seniority=level or None, country_code=country or None, limit=25, db_path=db)
        city_ranks = run_named_query("city_purchasing_power", db)
        role_summary = run_named_query("role_percentile_summary", db)
        sql_queries = load_analytics_queries()

        comparison = []
        if cities and stats["total_records"] > 0:
            try:
                comparison = compare_offers(
                    [
                        {"label": "Offer A", "city_id": city_a, "base_salary_local": salary_a},
                        {"label": "Offer B", "city_id": city_b, "base_salary_local": salary_b},
                    ],
                    role_family=role or None,
                    seniority=level or None,
                    db_path=db,
                )
            except ValueError:
                comparison = []

        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "stats": stats,
                "cities": cities,
                "benchmarks": benchmarks,
                "city_ranks": city_ranks,
                "role_summary": role_summary,
                "comparison": comparison,
                "sql_queries": sql_queries,
                "filters": {"role": role or "", "level": level or "", "country": country or ""},
                "cmp": {"city_a": city_a, "salary_a": salary_a, "city_b": city_b, "salary_b": salary_b},
            },
        )

    @application.post("/seed", include_in_schema=False)
    def seed_ui():
        seed_demo_data(application.state.db_path)
        return RedirectResponse(url="/", status_code=303)

    @application.get("/api/v1/health", tags=["System"])
    def health():
        return {"status": "ok", "stats": get_dashboard_stats(application.state.db_path)}

    @application.get("/api/v1/cities", tags=["Reference"])
    def api_cities():
        return {"cities": list_cities(application.state.db_path)}

    @application.get("/api/v1/benchmarks", tags=["Benchmarks"])
    def api_benchmarks(
        role_family: str | None = Query(default=None),
        seniority: str | None = Query(default=None),
        country_code: str | None = Query(default=None),
        city_id: str | None = Query(default=None),
        work_mode: str | None = Query(default=None),
        limit: int = Query(default=50, ge=1, le=500),
    ):
        rows = query_benchmarks(
            role_family=role_family,
            seniority=seniority,
            country_code=country_code,
            city_id=city_id,
            work_mode=work_mode,
            limit=limit,
            db_path=application.state.db_path,
        )
        return {"count": len(rows), "records": rows}

    @application.get("/api/v1/roles/summary", tags=["Analytics"])
    def api_role_summary():
        return {"summary": run_named_query("role_percentile_summary", application.state.db_path)}

    @application.get("/api/v1/cities/purchasing-power", tags=["Analytics"])
    def api_city_purchasing_power():
        return {"rankings": run_named_query("city_purchasing_power", application.state.db_path)}

    @application.get("/api/v1/work-modes", tags=["Analytics"])
    def api_work_modes():
        return {"breakdown": run_named_query("remote_vs_onsite_gap", application.state.db_path)}

    @application.post("/api/v1/compare", tags=["Comparator"])
    def api_compare(payload: CompareRequest):
        try:
            ranked = compare_offers(
                [o.model_dump() for o in payload.offers],
                role_family=payload.role_family,
                seniority=payload.seniority,
                db_path=application.state.db_path,
            )
            return {"ranked_offers": ranked}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @application.post("/api/v1/records", status_code=201, tags=["ETL"])
    def api_create_record(payload: SalaryRecordCreate):
        try:
            record_id, created = insert_salary_record(
                payload.model_dump(),
                source_name="api",
                db_path=application.state.db_path,
            )
            return {"id": record_id, "created": created}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @application.get("/api/v1/etl/runs", tags=["ETL"])
    def api_etl_runs():
        return {"runs": list_etl_runs(application.state.db_path)}

    return application


app = create_app()
