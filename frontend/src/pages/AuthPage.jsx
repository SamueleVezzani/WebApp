import { useState, useEffect } from "react";
import { AREE, apiFetch } from "../utils";

// page 1 AuthPage
export default function AuthPage({ initialMode = "login", onSwitchMode, onSuccess }) {

    const [isLogin, setIsLogin] = useState(initialMode !== "register");
    const [form, setForm] = useState({ username: "", email: "", password: "", area: "" });
    const [error, setError] = useState(null);
    const [submitting, setSubmitting] = useState(false);

    useEffect(() => {
        setIsLogin(initialMode !== "register");
        setError(null);
    }, [initialMode]);

    const handleChange = (event) => {
        setForm({ ...form, [event.target.name]: event.target.value });
    };

    const handleSubmit = async (event) => {
        event.preventDefault();
        setError(null);

        if (!isLogin && form.password.length < 8) {
            setError("La password deve contenere almeno 8 caratteri.");
            return;
        }

        setSubmitting(true);

        try {
            let endpoint;
            let payload;

            if (isLogin) {
                endpoint = "/api/login";
                payload = { email: form.email, password: form.password };
            } else {
                endpoint = "/api/register";
                payload = form;
            }

            const data = await apiFetch(endpoint, {
                method: "POST",
                body: JSON.stringify(payload),
            });

            onSuccess(data.user);
        } catch (err) {
            setError(err.message);
        } finally {
            setSubmitting(false);
        }
    };

    let titoloCard;
    let testoBottone;
    let testoCambioModalita;
    let campoUsername = null;
    let campoArea = null;
    let boxErrore = null;

    if (isLogin) {
        titoloCard = "Accedi a ExerciseSheets";
        testoBottone = "Accedi";
        testoCambioModalita = "Non hai un account? Registrati";
    } else {
        titoloCard = "Crea un account";
        testoBottone = "Registrati";
        testoCambioModalita = "Hai già un account? Accedi";
        campoUsername = (
            <div className="mb-3">
                <label className="form-label" htmlFor="username">Username</label>
                <input
                    id="username"
                    type="text"
                    name="username"
                    className="form-control"
                    value={form.username}
                    onChange={handleChange}
                    required
                />
            </div>
        );
        campoArea = (
            <div className="mb-3">
                <label className="form-label" htmlFor="regArea">Area di studio</label>
                <select
                    id="regArea"
                    name="area"
                    className="form-select"
                    value={form.area}
                    onChange={handleChange}
                    required
                >
                    <option value="">Seleziona un'area...</option>
                    {AREE.map((area) => <option key={area} value={area}>{area}</option>)}
                </select>
            </div>
        );
    }

    if (submitting) {
        testoBottone = "Attendere...";
    }

    if (error) {
        boxErrore = <div className="alert alert-danger py-2">{error}</div>;
    }

    return (
        <div className="row justify-content-center">
            <div className="col-md-5">
                <div className="card shadow-sm">
                    <div className="card-body p-4">
                        <h4 className="mb-3">{titoloCard}</h4>

                        {boxErrore}
                        <form onSubmit={handleSubmit}>

                            {campoUsername}

                            <div className="mb-3">
                                <label className="form-label" htmlFor="email">Email</label>
                                <input
                                    id="email"
                                    type="email"
                                    name="email"
                                    className="form-control"
                                    value={form.email}
                                    onChange={handleChange}
                                    required
                                />
                            </div>
                            <div className="mb-3">
                                <label className="form-label" htmlFor="password">Password</label>
                                <input
                                    id="password"
                                    type="password"
                                    name="password"
                                    className="form-control"
                                    value={form.password}
                                    onChange={handleChange}
                                    required
                                />
                            </div>

                            {campoArea}

                            <button
                                type="submit"
                                className="btn btn-primary w-100"
                                disabled={submitting}
                            >
                                {testoBottone}
                            </button>
                        </form>
                        <div className="text-center mt-3">
                            <button
                                type="button"
                                className="btn btn-link btn-sm"
                                onClick={() => {
                                    const nextIsLogin = !isLogin;
                                    setIsLogin(nextIsLogin);
                                    setError(null);
                                    onSwitchMode(nextIsLogin ? "login" : "register");
                                }}
                            >
                                {testoCambioModalita}
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
