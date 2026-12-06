import { useState, useEffect } from "react";
import { Link } from "react-router";
import { apiFetch } from "../utils";
import SheetCard from "../components/SheetCard";

// page 0 HomePage
export default function HomePage({ user }) {
    const [recentSheets, setRecentSheets] = useState([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        let endpoint = "/api/sheets?sort=created_at_desc&per_page=3";
        if (user && user.area) {
            endpoint += `&area=${encodeURIComponent(user.area)}`;
        }

        apiFetch(endpoint)
            .then((data) => {
                setRecentSheets(data.items || []);
            })
            .catch(() => {
                setRecentSheets([]);
            })
            .finally(() => {
                setLoading(false);
            });
    }, [user]);

    let bottoneAzioneSecondaria;
    if (user) {
        bottoneAzioneSecondaria = (
            <Link to="/upload" className="btn btn-outline-primary btn-lg">+ Carica una scheda</Link>
        );
    } else {
        bottoneAzioneSecondaria = (
            <Link to="/register" className="btn btn-outline-primary btn-lg">Crea un account</Link>
        );
    }

    let sezioneRecenti;
    if (loading) {
        //aggiunta placeholder per migliorare performance del caricamento per via dei troppi cambi di layout 
        sezioneRecenti = (
            <div className="row g-4">
                {[0, 1, 2].map((idx) => (
                    <div key={idx} className="col-md-4">
                        <div className="card h-100 shadow-sm placeholder-glow">
                            <div
                                className="bg-secondary-subtle border-bottom"
                                style={{ height: "200px" }}
                            />
                            <div className="card-body">
                                <span className="placeholder col-4 mb-2 d-block" />
                                <span className="placeholder col-8 mb-2 d-block" />
                                <span className="placeholder col-12 d-block" />
                            </div>
                        </div>
                    </div>
                ))}
            </div>
        );
    } else if (recentSheets.length === 0) {
        sezioneRecenti = (
            <div className="alert alert-secondary text-center">
                {user?.area ? "Nessuna scheda nella tua area." : "Nessuna scheda ancora pubblicata."}
            </div>
        );
    } else {
        sezioneRecenti = (
            <div className="row g-4">
                {recentSheets.map((sheet) => (
                    <div key={sheet.id} className="col-md-4">
                        <SheetCard sheet={sheet} />
                    </div>
                ))}
            </div>
        );
    }

    return (
        <div>
            <div className="p-5 mb-5 bg-white rounded-3 shadow-sm border text-center">
                <h1 className="display-6 fw-bold mb-3">ExerciseSheets</h1>
                <p className="lead text-muted mx-auto mb-4" style={{ maxWidth: "680px" }}>
                    La piattaforma collaborativa per studenti dove trovare,
                    condividere e valutare file di esercizi, simulazioni d'esame e
                    soluzioni, divise per area di studio e materia.
                </p>
                <div className="d-flex justify-content-center gap-3 flex-wrap">
                    <Link to="/sheets" className="btn btn-primary btn-lg">Esplora il catalogo</Link>
                    {bottoneAzioneSecondaria}
                </div>
            </div>

            <div className="d-flex justify-content-between align-items-center mb-3">
                <h2 className="h4 mb-0">
                    {user?.area ? "Ultime schede nella tua area" : "Ultime schede caricate"}
                </h2>
                <Link to="/sheets" className="btn btn-link text-decoration-none p-0">Vedi tutte →</Link>
            </div>
            {sezioneRecenti}
        </div>
    );
}
