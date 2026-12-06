import { useState, useEffect } from "react";
import { Link, Navigate, useParams } from "react-router";
import { apiFetch } from "../utils";

export default function DetailsRoute({ user }) {
    const { id } = useParams();
    if (!/^\d+$/.test(id)) return <Navigate to="/" replace />;
    return <SheetDetails sheetId={Number(id)} loggedUser={user} />;
}

// page 3 SheetDetails
function SheetDetails({ sheetId, loggedUser }) {
    const [sheet, setSheet] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    // stati per commenti
    const [comments, setComments] = useState([]);
    const [loadingComments, setLoadingComments] = useState(true);
    const [commentBody, setCommentBody] = useState("");
    const [exerciseRef, setExerciseRef] = useState("");
    const [submittingComment, setSubmittingComment] = useState(false);

    // stati per rating
    const [ratingInfo, setRatingInfo] = useState({
        has_solutions: false,
        average_rating: null,
        ratings_count: 0,
        user_rating: null,
    });
    const [ratingValue, setRatingValue] = useState(5);
    const [submittingRating, setSubmittingRating] = useState(false);

    // errori su interazioni utente come rating o commento
    const [feedbackError, setFeedbackError] = useState(null);

    useEffect(() => {
        setLoading(true);
        setError(null);

        apiFetch(`/api/sheets/${sheetId}`)
            .then(setSheet)
            .catch((err) => setError(err.message))
            .finally(() => setLoading(false));
    }, [sheetId]);

    useEffect(() => {
        if (!sheetId) return;

        setLoadingComments(true);
        setFeedbackError(null);

        apiFetch(`/api/sheets/${sheetId}/comments`)
            .then((data) => {
                if (Array.isArray(data)) {
                    setComments(data);
                } else {
                    setComments([]);
                }
            })
            .catch((err) => {
                setComments([]);
                setFeedbackError(err.message);
            })
            .finally(() => setLoadingComments(false));

        apiFetch(`/api/sheets/${sheetId}/rating`)
            .then((data) => {
                setRatingInfo(data);
                if (data.user_rating) {
                    setRatingValue(data.user_rating);
                }
            })
            .catch(() => { });
    }, [sheetId, loggedUser]);

    async function handleSubmitRating(event) {
        event.preventDefault();
        setSubmittingRating(true);
        setFeedbackError(null);

        try {
            const updated = await apiFetch(`/api/sheets/${sheetId}/rating`, {
                method: "POST",
                body: JSON.stringify({ rating: Number(ratingValue) }),
            });
            setRatingInfo(updated);
        } catch (err) {
            setFeedbackError(err.message);
        } finally {
            setSubmittingRating(false);
        }
    }

    async function handleSubmitComment(event) {
        event.preventDefault();
        if (!commentBody.trim()) return;

        setSubmittingComment(true);
        setFeedbackError(null);

        try {
            const payload = { body: commentBody.trim() };
            if (exerciseRef.trim()) {
                payload.exercise_reference = exerciseRef.trim();
            }

            const created = await apiFetch(`/api/sheets/${sheetId}/comments`, {
                method: "POST",
                body: JSON.stringify(payload),
            });

            setComments((prev) => [created, ...prev]);
            setCommentBody("");
            setExerciseRef("");
        } catch (err) {
            setFeedbackError(err.message);
        } finally {
            setSubmittingComment(false);
        }
    }

    async function handleDeleteComment(commentId) {
        if (!window.confirm("Vuoi eliminare questo commento?")) return;
        setFeedbackError(null);

        try {
            await apiFetch(`/api/comments/${commentId}`, { method: "DELETE" });
            setComments((prev) => prev.filter((c) => c.id !== commentId));
        } catch (err) {
            setFeedbackError(err.message);
        }
    }

    if (loading) {
        return <div className="text-center py-5 text-muted">Caricamento dettaglio scheda...</div>;
    }
    if (error) {
        return (
            <div>
                <Link to="/sheets" className="btn btn-outline-secondary btn-sm mb-3">← Torna al catalogo</Link>
                <div className="alert alert-danger">{error}</div>
            </div>
        );
    }

    if (!sheet) return null;

    // preparazione badge
    let badgeArea = null;
    if (sheet.area) {
        badgeArea = <span className="badge bg-primary">{sheet.area}</span>;
    }

    let badgeMateria = null;
    if (sheet.subject) {
        badgeMateria = <span className="badge bg-secondary">{sheet.subject}</span>;
    }

    let badgeSoluzioni;
    if (sheet.has_solutions) {
        badgeSoluzioni = <span className="badge bg-success">Con soluzioni</span>;
    } else {
        badgeSoluzioni = <span className="badge bg-light text-dark border">Solo tracce</span>;
    }

    let badgeDifficolta = null;
    if (sheet.difficulty) {
        badgeDifficolta = (
            <span className="badge bg-warning text-dark">
                Difficoltà: {sheet.difficulty}
            </span>
        );
    }

    let nomeAutore = "Utente";
    if (sheet.user_username) {
        nomeAutore = sheet.user_username;
    }

    let testoData = "";
    if (sheet.created_at) {
        const dataFormattata = new Date(sheet.created_at).toLocaleDateString("it-IT");
        testoData = ` il ${dataFormattata}`;
    }

    let testoDescrizione = "Nessuna descrizione fornita per questa scheda.";
    if (sheet.description) {
        testoDescrizione = sheet.description;
    }

    // preparazione blocco valutazione
    let testoMediaVoti = "Nessuna valutazione";
    if (ratingInfo.average_rating !== null && ratingInfo.average_rating !== undefined) {
        testoMediaVoti = `${ratingInfo.average_rating} / 5 (${ratingInfo.ratings_count} voti)`;
    }

    let testoBottoneVoto = "Invia voto";
    if (submittingRating) {
        testoBottoneVoto = "Salvo...";
    } else if (ratingInfo.user_rating) {
        testoBottoneVoto = "Aggiorna voto";
    }

    let votoCorrenteBox = null;
    if (ratingInfo.user_rating) {
        votoCorrenteBox = (
            <small className="text-muted">
                Il tuo voto attuale: <strong>{ratingInfo.user_rating}/5</strong>
            </small>
        );
    }

    const isOwner = Boolean(loggedUser && sheet.user_id && loggedUser.id === sheet.user_id);

    let contenutoValutazione;
    if (!sheet.has_solutions) {
        contenutoValutazione = (
            <p className="text-muted small mb-0">
                Questa scheda non ha soluzioni, quindi non può ricevere una valutazione.
            </p>
        );
    } else if (!loggedUser) {
        contenutoValutazione = (
            <p className="text-muted small mb-0">
                Accedi per lasciare una valutazione da 1 a 5 stelle.
            </p>
        );
    } else if (isOwner) {
        contenutoValutazione = (
            <p className="text-muted small mb-0">
                Non puoi valutare una scheda che hai caricato tu.
            </p>
        );
    } else {
        contenutoValutazione = (
            <form onSubmit={handleSubmitRating} className="d-flex align-items-center gap-2 flex-wrap">
                <select
                    className="form-select form-select-sm w-auto"
                    value={ratingValue}
                    onChange={(e) => setRatingValue(Number(e.target.value))}
                    disabled={submittingRating}
                >
                    <option value={5}>5 stelle</option>
                    <option value={4}>4 stelle</option>
                    <option value={3}>3 stelle</option>
                    <option value={2}>2 stelle</option>
                    <option value={1}>1 stella</option>
                </select>
                <button
                    type="submit"
                    className="btn btn-primary btn-sm"
                    disabled={submittingRating}
                >
                    {testoBottoneVoto}
                </button>
                {votoCorrenteBox}
            </form>
        );
    }

    // blocco commenti
    let testoBottoneCommento = "Pubblica commento";
    if (submittingComment) {
        testoBottoneCommento = "Pubblico...";
    }

    let formCommento;
    if (loggedUser) {
        formCommento = (
            <form onSubmit={handleSubmitComment} className="mb-4">
                <div className="mb-2">
                    <input
                        type="text"
                        className="form-control form-control-sm"
                        maxLength={120}
                        placeholder="Riferimento esercizio opzionale (es. Esercizio 2, punto b)"
                        value={exerciseRef}
                        onChange={(e) => setExerciseRef(e.target.value)}
                        disabled={submittingComment}
                    />
                </div>
                <div className="mb-2">
                    <textarea
                        className="form-control form-control-sm"
                        rows="3"
                        maxLength={2000}
                        placeholder="Scrivi un commento, chiarimento o consiglio..."
                        value={commentBody}
                        onChange={(e) => setCommentBody(e.target.value)}
                        disabled={submittingComment}
                        required
                    />
                </div>
                <div className="d-flex justify-content-between align-items-center">
                    <small className="text-muted">{commentBody.length}/2000</small>
                    <button
                        type="submit"
                        className="btn btn-primary btn-sm"
                        disabled={submittingComment || !commentBody.trim()}
                    >
                        {testoBottoneCommento}
                    </button>
                </div>
            </form>
        );
    } else {
        formCommento = (
            <p className="text-muted small mb-3">Accedi per pubblicare un commento.</p>
        );
    }

    let elencoCommenti;
    if (loadingComments) {
        elencoCommenti = <p className="text-muted small mb-0">Caricamento commenti...</p>;
    } else if (comments.length === 0) {
        elencoCommenti = <p className="text-muted small mb-0">Nessun commento ancora presente.</p>;
    } else {
        elencoCommenti = (
            <div className="list-group list-group-flush">
                {comments.map((c) => {
                    let nomeCommentatore = "Utente";
                    if (c.username) {
                        nomeCommentatore = c.username;
                    }

                    let badgeRiferimento = null;
                    if (c.exercise_reference) {
                        badgeRiferimento = (
                            <span className="badge bg-light text-dark border ms-2">
                                {c.exercise_reference}
                            </span>
                        );
                    }

                    let dataCommento = null;
                    if (c.created_at) {
                        dataCommento = (
                            <small className="text-muted d-block">
                                {new Date(c.created_at).toLocaleString("it-IT")}
                            </small>
                        );
                    }

                    let pulsanteElimina = null;
                    if (loggedUser && loggedUser.id === c.user_id) {
                        pulsanteElimina = (
                            <button
                                type="button"
                                className="btn btn-outline-danger btn-sm"
                                onClick={() => handleDeleteComment(c.id)}
                            >Elimina
                            </button>
                        );
                    }

                    return (
                        <div key={c.id} className="list-group-item px-0">
                            <div className="d-flex justify-content-between align-items-start gap-2">
                                <div>
                                    <strong>{nomeCommentatore}</strong>
                                    {badgeRiferimento}
                                    {dataCommento}
                                </div>
                                {pulsanteElimina}
                            </div>
                            <p className="mt-2 mb-0 small" style={{ whiteSpace: "pre-line" }}>
                                {c.body}
                            </p>
                        </div>
                    );
                })}
            </div>
        );
    }

    let boxFeedbackErrore = null;
    if (feedbackError) {
        boxFeedbackErrore = <div className="alert alert-danger py-2 small">{feedbackError}</div>;
    }

    let bottoneDownload = (
        <p className="text-muted small mb-0">
            Accedi per scaricare il PDF.
        </p>
    );

    if (loggedUser) {
        bottoneDownload = (
            <a
                href={`/api/sheets/${sheet.id}/download`}
                className="btn btn-primary"
                target="_blank"
                rel="noopener noreferrer"
            >Scarica PDF</a>
        );
    }

    let bottoneSoluzioni = null;
    if (loggedUser && sheet.has_solution_file) {
        bottoneSoluzioni = (
            <a
                href={`/api/sheets/${sheet.id}/solutions/download`}
                className="btn btn-outline-success"
                target="_blank"
                rel="noopener noreferrer"
            >Scarica soluzioni</a>
        );
    }

    return (
        <div>
            <Link to="/sheets" className="btn btn-outline-secondary btn-sm mb-3">← Torna al catalogo</Link>
            <div className="row g-4">
                <div className="col-md-5">
                    <div className="card shadow-sm">
                        <img
                            src={`/api/sheets/${sheet.id}/preview`}
                            alt={sheet.title}
                            className="card-img-top border-bottom"
                        />
                        <div className="card-body d-grid gap-2">
                            {bottoneDownload}
                            {bottoneSoluzioni}
                        </div>
                    </div>
                </div>

                <div className="col-md-7">
                    <div className="card shadow-sm mb-4">
                        <div className="card-body p-4">
                            <div className="d-flex flex-wrap gap-2 mb-2">
                                {badgeArea}
                                {badgeMateria}
                                {badgeSoluzioni}
                                {badgeDifficolta}
                            </div>

                            <h3 className="card-title mb-3">{sheet.title}</h3>

                            <p className="text-muted small mb-4">
                                Caricato da <strong>{nomeAutore}</strong>{testoData}
                            </p>
                            <h6>Descrizione / Argomenti</h6>
                            <p className="card-text">{testoDescrizione}</p>
                        </div>
                    </div>

                    {boxFeedbackErrore}

                    <div className="card shadow-sm mb-4">
                        <div className="card-body p-4">
                            <div className="d-flex justify-content-between align-items-center flex-wrap gap-2 mb-2">
                                <h5 className="mb-0">Valutazione soluzioni</h5>
                                <span className="badge bg-warning text-dark">
                                    {testoMediaVoti}
                                </span>
                            </div>
                            {contenutoValutazione}
                        </div>
                    </div>

                    <div className="card shadow-sm">
                        <div className="card-body p-4">
                            <h5 className="mb-3">Commenti ({comments.length})</h5>
                            {formCommento}
                            {elencoCommenti}
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
