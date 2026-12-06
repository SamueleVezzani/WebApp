import { Link } from "react-router";

// componente 2 Navbar
export default function Navbar({ user, onLogout }) {
    let menuUtente;
    if (user) {
        menuUtente = (
            <>
                <Link to="/upload" className="btn btn-sm btn-primary">+ Carica PDF</Link>
                <Link to="/me/profile" className="btn btn-link nav-link p-0">
                    {user.username} ({user.reputation_score ?? 0} pt)
                </Link>
                <button
                    type="button"
                    className="btn btn-sm btn-outline-light"
                    onClick={onLogout}>Esci
                </button>
            </>
        );
    } else {
        menuUtente = (
            <Link to="/login" className="btn btn-sm btn-outline-light">Accedi / Registrati</Link>
        );
    }

    return (
        <nav className="navbar navbar-expand-lg navbar-dark bg-dark mb-4">
            <div className="container">
                <Link to="/" className="navbar-brand btn btn-link text-decoration-none fw-bold p-0">ExerciseSheets</Link>
                <div className="d-flex align-items-center gap-3">
                    <Link to="/sheets" className="btn btn-link nav-link p-0">Esplora</Link>
                    {menuUtente}
                </div>
            </div>
        </nav>
    );
}
