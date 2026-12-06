import { Link } from "react-router";

// componente 0 Footer
export default function Footer() {
    return (
        <footer className="bg-dark text-light border-top py-4 mt-auto">
            <div className="container d-flex flex-column flex-sm-row justify-content-between align-items-center gap-3 small">
                <div>
                    <strong className="me-2">ExerciseSheets</strong>
                    <span className="text-secondary">
                        Condivisione collaborativa di schede di esercizi e simulazioni d'esame.
                    </span>
                </div>

                <div className="d-flex flex-wrap gap-3">
                    <Link to="/" className="btn btn-link text-decoration-none p-0 small">Home</Link>
                    <Link to="/sheets" className="btn btn-link text-decoration-none p-0 small">Catalogo</Link>
                    <Link to="/upload" className="btn btn-link text-decoration-none p-0 small">Carica PDF</Link>
                    <Link to="/me/profile" className="btn btn-link text-decoration-none p-0 small">Profilo</Link>
                </div>
            </div>
        </footer>
    );
}
