import { useState, useEffect } from "react";
import { AREE, apiFetch } from "../utils";
import SheetCard from "../components/SheetCard";

// page 2 Catalogue
export default function Catalogue() {
    const [sheets, setSheets] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    const PER_PAGE = 12;

    const [q, setQ] = useState(""); // testo digitato nel campo di ricerca
    const [appliedQ, setAppliedQ] = useState(""); // testo effettivamente cercato (dopo "Cerca")
    const [area, setArea] = useState("");
    const [onlySolutions, setOnlySolutions] = useState(false);
    const [sort, setSort] = useState("created_at_desc");

    const [page, setPage] = useState(1);
    const [totalPages, setTotalPages] = useState(1);
    const [total, setTotal] = useState(0);

    // "cancelled" evita che una risposta vecchia sovrascriva quella più recente.
    useEffect(() => {
        let cancelled = false;
        setLoading(true);
        setError(null);

        const params = new URLSearchParams();
        if (appliedQ) {
            params.set("q", appliedQ);
        }
        if (area) {
            params.set("area", area);
        }
        if (onlySolutions) {
            params.set("has_solutions", "true");
        }
        params.set("sort", sort);
        params.set("page", String(page));
        params.set("per_page", String(PER_PAGE));

        apiFetch(`/api/sheets?${params.toString()}`)
            .then((data) => {
                if (cancelled) return;
                const pagineTotali = data.total_pages || 1;
                // se la pagina richiesta non esiste (es. schede eliminate), torna all'ultima
                if (page > pagineTotali) {
                    setPage(pagineTotali);
                    return;
                }
                setSheets(data.items || []);
                setTotal(data.total ?? 0);
                setTotalPages(pagineTotali);
                setLoading(false);
            })
            .catch((err) => {
                if (cancelled) return;
                setError(err.message);
                setLoading(false);
            });

        return () => {
            cancelled = true;
        };
    }, [appliedQ, area, onlySolutions, sort, page]);

    const handleSearchSubmit = (event) => {
        event.preventDefault();
        setAppliedQ(q.trim());
        setPage(1);
    };

    // ogni cambio di filtro riparte dalla prima pagina
    const changeArea = (value) => { setArea(value); setPage(1); };
    const changeSort = (value) => { setSort(value); setPage(1); };
    const changeOnlySolutions = (value) => { setOnlySolutions(value); setPage(1); };

    const goToPage = (nextPage) => {
        setPage(nextPage);
        window.scrollTo({ top: 0, behavior: "smooth" });
    };

    let contenuto;
    if (loading) {
        contenuto = <div className="text-center py-5 text-muted">Caricamento schede...</div>;
    } else if (error) {
        contenuto = <div className="alert alert-danger">{error}</div>;
    } else if (sheets.length === 0) {
        contenuto = (
            <div className="alert alert-secondary text-center py-4">
                Nessuna scheda trovata con questi filtri. Carica tu la prima!
            </div>
        );
    } else {
        contenuto = (
            <div className="row g-4">
                {sheets.map((sheet) => (
                    <div key={sheet.id} className="col-md-6 col-lg-4">
                        <SheetCard sheet={sheet} />
                    </div>
                ))}
            </div>
        );
    }

    let conteggioRisultati = null;
    let paginazione = null;
    if (!loading && !error && total > 0) {
        const primo = (page - 1) * PER_PAGE + 1;
        const ultimo = Math.min(page * PER_PAGE, total);
        conteggioRisultati = (
            <p className="text-muted small mb-3">
                {total === 1 ? "1 scheda trovata" : `${total} schede trovate`}
                {totalPages > 1 && ` (mostrate ${primo}–${ultimo})`}
            </p>
        );

        if (totalPages > 1) {
            paginazione = (
                <nav
                    aria-label="Paginazione catalogo"
                    className="d-flex justify-content-center align-items-center gap-3 mt-4"
                >
                    <button
                        type="button"
                        className="btn btn-outline-primary btn-sm"
                        onClick={() => goToPage(page - 1)}
                        disabled={page <= 1}
                    >← Precedente
                    </button>
                    <span className="small text-muted">Pagina {page} di {totalPages}</span>
                    <button
                        type="button"
                        className="btn btn-outline-primary btn-sm"
                        onClick={() => goToPage(page + 1)}
                        disabled={page >= totalPages}
                    >Successiva →
                    </button>
                </nav>
            );
        }
    }

    return (
        <div>
            <div className="card shadow-sm mb-4">
                <div className="card-body">
                    <form onSubmit={handleSearchSubmit} className="row g-2 align-items-center">
                        <div className="col-md-4">
                            <input
                                type="text"
                                className="form-control"
                                placeholder="Cerca titolo, materia, argomento..."
                                value={q}
                                onChange={(e) => setQ(e.target.value)}
                            />
                        </div>

                        <div className="col-md-3">
                            <select
                                className="form-select"
                                value={area}
                                onChange={(e) => changeArea(e.target.value)}
                            >
                                <option value="">Tutte le aree</option>
                                {AREE.map((area) => <option key={area} value={area}>{area}</option>)}
                            </select>
                        </div>

                        <div className="col-md-3">
                            <select
                                className="form-select"
                                value={sort}
                                onChange={(e) => changeSort(e.target.value)}
                            >
                                <option value="created_at_desc">Più recenti</option>
                                <option value="created_at_asc">Meno recenti</option>
                                <option value="difficulty_asc">Difficoltà: Base → Esame</option>
                                <option value="difficulty_desc">Difficoltà: Esame → Base</option>
                            </select>
                        </div>

                        <div className="col-md-2 d-grid">
                            <button type="submit" className="btn btn-primary">Cerca</button>
                        </div>

                        <div className="col-12 mt-2">
                            <div className="form-check">
                                <input
                                    id="filterSolutions"
                                    type="checkbox"
                                    className="form-check-input"
                                    checked={onlySolutions}
                                    onChange={(e) => changeOnlySolutions(e.target.checked)}
                                />
                                <label htmlFor="filterSolutions" className="form-check-label small">
                                    Mostra solo schede con soluzioni
                                </label>
                            </div>
                        </div>
                    </form>
                </div>
            </div>

            {conteggioRisultati}
            {contenuto}
            {paginazione}
        </div>
    );
}
