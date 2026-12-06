import { Link } from "react-router";

// componente 1 SheetCard
export default function SheetCard({ sheet }) {
    return (
        <div className="card h-100 shadow-sm">
            <Link to={`/sheets/${sheet.id}`}>
                <img
                    src={`/api/sheets/${sheet.id}/preview`}
                    alt={sheet.title}
                    className="card-img-top border-bottom w-100"
                    style={{ height: "200px", objectFit: "cover" }}
                />
            </Link>
            <div className="card-body d-flex flex-column">
                <div className="d-flex flex-wrap gap-1 mb-2">
                    {sheet.area && <span className="badge bg-primary">{sheet.area}</span>}
                    {sheet.subject && <span className="badge bg-secondary">{sheet.subject}</span>}
                    {sheet.has_solutions && <span className="badge bg-success">Con soluzioni</span>}
                </div>
                <h3 className="h6 card-title mb-2">
                    <Link to={`/sheets/${sheet.id}`} className="text-reset text-decoration-none">
                        {sheet.title}
                    </Link>
                </h3>
                <p className="card-text text-muted small flex-grow-1">
                    {sheet.description || "Nessuna descrizione disponibile."}
                </p>
                <Link to={`/sheets/${sheet.id}`} className="btn btn-outline-primary btn-sm mt-2 align-self-start">
                    Apri scheda
                </Link>
            </div>
        </div>
    );
}
