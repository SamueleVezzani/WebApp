import { useState, useEffect } from "react";
import { Link } from "react-router";
import { apiFetch, AREE as AREAS } from "../utils";

export default function ProfilePage({ user, onAccountDeleted, onUserUpdate }) {
    const [mySheets, setMySheets] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    // stati per la modifica della bio
    const [editingBio, setEditingBio] = useState(false);
    const [bioInput, setBioInput] = useState(user?.bio || "");
    const [savingBio, setSavingBio] = useState(false);
    const [bioError, setBioError] = useState(null);

    // stati per la modifica dell'area
    const [editingArea, setEditingArea] = useState(false);
    const [areaInput, setAreaInput] = useState(user?.area || "");
    const [savingArea, setSavingArea] = useState(false);
    const [areaError, setAreaError] = useState(null);

    // stati per l'eliminazione dell'account
    const [confirmingDelete, setConfirmingDelete] = useState(false);
    const [deletePassword, setDeletePassword] = useState("");
    const [deletingAccount, setDeletingAccount] = useState(false);
    const [deleteError, setDeleteError] = useState(null);

    useEffect(() => {
        setBioInput(user?.bio || "");
        setAreaInput(user?.area || "");
    }, [user]);

    useEffect(() => {
        if (!user) {
            return;
        }

        setLoading(true);
        setError(null);

        apiFetch("/api/me/my_sheets")
            .then((data) => {
                setMySheets(data.items || []);
            })
            .catch((err) => setError(err.message))
            .finally(() => setLoading(false));
    }, [user]);

    async function handleSaveBio(event) {
        event.preventDefault();
        setSavingBio(true);
        setBioError(null);

        try {
            const updatedUser = await apiFetch("/api/me/profile", {
                method: "PATCH",
                body: JSON.stringify({ bio: bioInput }),
            });
            onUserUpdate(updatedUser);
            setEditingBio(false);
        } catch (err) {
            setBioError(err.message);
        } finally {
            setSavingBio(false);
        }
    }

    async function handleSaveArea(event) {
        event.preventDefault();
        setSavingArea(true);
        setAreaError(null);

        try {
            const updatedUser = await apiFetch("/api/me/profile", {
                method: "PATCH",
                body: JSON.stringify({ area: areaInput }),
            });
            onUserUpdate(updatedUser);
            setEditingArea(false);
        } catch (err) {
            setAreaError(err.message);
        } finally {
            setSavingArea(false);
        }
    }

    async function handleDelete(sheetId) {
        const conferma = window.confirm("Sei sicuro di voler eliminare questa scheda?");
        if (!conferma) {
            return;
        }

        try {
            await apiFetch(`/api/sheets/${sheetId}/delete`, { method: "DELETE" });
            const updatedList = mySheets.filter((item) => item.id !== sheetId);
            setMySheets(updatedList);
        } catch (err) {
            alert("Errore durante l'eliminazione: " + err.message);
        }
    }

    function cancelDeleteAccount() {
        setConfirmingDelete(false);
        setDeletePassword("");
        setDeleteError(null);
    }

    async function handleDeleteAccount(event) {
        event.preventDefault();
        setDeleteError(null);
        setDeletingAccount(true);

        try {
            await apiFetch("/api/me", {
                method: "DELETE",
                body: JSON.stringify({ password: deletePassword }),
            });
            onAccountDeleted();
        } catch (err) {
            setDeleteError(err.message);
            setDeletingAccount(false);
        }
    }

    if (!user) {
        return null;
    }

    let testoArea = "Non specificata";
    if (user.area) {
        testoArea = user.area;
    }

    let testoBio = "Nessuna bio inserita.";
    if (user.bio) {
        testoBio = user.bio;
    }

    let reputazione = 0;
    if (user.reputation_score) {
        reputazione = user.reputation_score;
    }

    let contenutoSchede;
    if (loading) {
        contenutoSchede = <div className="text-muted py-4">Caricamento delle tue schede...</div>;
    } else if (error) {
        contenutoSchede = <div className="alert alert-danger">{error}</div>;
    } else if (mySheets.length === 0) {
        contenutoSchede = (
            <div className="alert alert-light border text-center py-4">
                <p className="mb-3">Non hai ancora caricato nessuna scheda.</p>
                <Link to="/upload" className="btn btn-primary btn-sm">+ Carica la tua prima scheda</Link>
            </div>
        );
    } else {
        contenutoSchede = (
            <div className="list-group shadow-sm">
                {mySheets.map((sheet) => (
                    <div
                        key={sheet.id}
                        className="list-group-item d-flex justify-content-between align-items-center flex-wrap gap-2"
                    >
                        <div>
                            <h6 className="mb-1">{sheet.title}</h6>
                            <small className="text-muted">
                                {sheet.area} • {sheet.subject}
                            </small>
                        </div>

                        <div className="d-flex gap-2">
                            <Link to={`/sheets/${sheet.id}`} className="btn btn-outline-primary btn-sm">Apri</Link>
                            <button
                                type="button"
                                className="btn btn-outline-danger btn-sm"
                                onClick={() => handleDelete(sheet.id)}
                            >Elimina
                            </button>
                        </div>
                    </div>
                ))}
            </div>
        );
    }

    return (
        <div className="row g-4">
            <div className="col-md-4">
                <div className="card shadow-sm">
                    <div className="card-body text-center p-4">
                        <div
                            className="rounded-circle bg-primary text-white d-inline-flex align-items-center justify-content-center mb-3"
                            style={{ width: "64px", height: "64px", fontSize: "1.5rem", fontWeight: "bold" }}
                        >
                            {user.username.charAt(0).toUpperCase()}
                        </div>

                        <h4 className="mb-1">{user.username}</h4>
                        <p className="text-muted small mb-2">{user.email}</p>

                        {!editingBio ? (
                            <>
                                <p className="small text-secondary mb-2">{testoBio}</p>
                                <button
                                    type="button"
                                    className="btn btn-outline-secondary btn-sm mb-3"
                                    onClick={() => {
                                        setBioError(null);
                                        setBioInput(user.bio || "");
                                        setEditingBio(true);
                                    }}
                                >Modifica bio</button>
                            </>
                        ) : (
                            <form onSubmit={handleSaveBio} className="text-start mb-3">
                                {bioError && <div className="alert alert-danger py-1 small">{bioError}</div>}
                                <textarea
                                    className="form-control form-control-sm mb-2"
                                    rows="3"
                                    maxLength={300}
                                    placeholder="Scrivi una breve bio (max 300 caratteri)..."
                                    value={bioInput}
                                    onChange={(e) => setBioInput(e.target.value)}
                                />
                                <div className="d-flex justify-content-between align-items-center">
                                    <small className="text-muted">{bioInput.length}/300</small>
                                    <div className="d-flex gap-1">
                                        <button
                                            type="button"
                                            className="btn btn-light btn-sm border"
                                            onClick={() => setEditingBio(false)}
                                            disabled={savingBio}
                                        >Annulla</button>
                                        <button
                                            type="submit"
                                            className="btn btn-primary btn-sm"
                                            disabled={savingBio}
                                        >
                                            {savingBio ? "Salvo..." : "Salva"}
                                        </button>
                                    </div>
                                </div>
                            </form>
                        )}

                        <ul className="list-group list-group-flush text-start small border-top">
                            <li className="list-group-item px-0">
                                <div className="d-flex justify-content-between align-items-center">
                                    <span className="text-muted">Area di studio</span>
                                    {!editingArea && (
                                        <div className="d-flex align-items-center gap-2">
                                            <strong>{testoArea}</strong>
                                            <button
                                                type="button"
                                                className="btn btn-link btn-sm p-0 text-decoration-none"
                                                onClick={() => {
                                                    setAreaError(null);
                                                    setAreaInput(user.area || "");
                                                    setEditingArea(true);
                                                }}
                                            >Modifica
                                            </button>
                                        </div>
                                    )}
                                </div>

                                {editingArea && (
                                    <form onSubmit={handleSaveArea} className="mt-2">
                                        {areaError && (
                                            <div className="alert alert-danger py-1 small">{areaError}</div>
                                        )}
                                        <select
                                            className="form-select form-select-sm mb-2"
                                            value={areaInput}
                                            onChange={(e) => setAreaInput(e.target.value)}
                                            required
                                        >
                                            <option value="">Seleziona un'area...</option>
                                            {AREAS.map((area) => (
                                                <option key={area} value={area}>
                                                    {area}
                                                </option>
                                            ))}
                                        </select>
                                        <div className="d-flex justify-content-end gap-1">
                                            <button
                                                type="button"
                                                className="btn btn-light btn-sm border"
                                                onClick={() => setEditingArea(false)}
                                                disabled={savingArea}
                                            >
                                                Annulla
                                            </button>
                                            <button
                                                type="submit"
                                                className="btn btn-primary btn-sm"
                                                disabled={savingArea || !areaInput}
                                            >
                                                {savingArea ? "Salvo..." : "Salva"}
                                            </button>
                                        </div>
                                    </form>
                                )}
                            </li>
                            <li className="list-group-item d-flex justify-content-between px-0">
                                <span className="text-muted">Reputazione</span>
                                <span className="badge bg-success">{reputazione} pt</span>
                            </li>
                            <li className="list-group-item d-flex justify-content-between px-0">
                                <span className="text-muted">Schede caricate</span>
                                <strong>{mySheets.length}</strong>
                            </li>
                        </ul>
                        <hr className="my-3" />
                        {!confirmingDelete ? (
                            <button
                                type="button"
                                className="btn btn-outline-danger btn-sm w-100"
                                onClick={() => setConfirmingDelete(true)}
                            >Elimina account
                            </button>
                        ) : (
                            <form onSubmit={handleDeleteAccount} className="text-start">
                                <p className="small text-danger mb-2">
                                    Questa azione è definitiva: verranno eliminati il tuo account,
                                    le schede che hai caricato, i tuoi commenti e le tue valutazioni.
                                </p>
                                {deleteError && (
                                    <div className="alert alert-danger py-1 small">{deleteError}</div>
                                )}
                                <label className="form-label small mb-1" htmlFor="deletePassword">
                                    Inserisci la password per confermare
                                </label>
                                <input
                                    id="deletePassword"
                                    type="password"
                                    className="form-control form-control-sm mb-2"
                                    autoComplete="current-password"
                                    value={deletePassword}
                                    onChange={(e) => setDeletePassword(e.target.value)}
                                    disabled={deletingAccount}
                                    autoFocus
                                    required
                                />
                                <div className="d-flex gap-2">
                                    <button
                                        type="button"
                                        className="btn btn-light btn-sm border flex-fill"
                                        onClick={cancelDeleteAccount}
                                        disabled={deletingAccount}
                                    >Annulla
                                    </button>
                                    <button
                                        type="submit"
                                        className="btn btn-danger btn-sm flex-fill"
                                        disabled={deletingAccount || !deletePassword}
                                    >
                                        {deletingAccount ? "Elimino..." : "Elimina definitivamente"}
                                    </button>
                                </div>
                            </form>
                        )}
                    </div>
                </div>
            </div>

            <div className="col-md-8">
                <div className="d-flex justify-content-between align-items-center mb-3">
                    <h4 className="mb-0">Le mie schede</h4>
                    <Link to="/upload" className="btn btn-primary btn-sm">+ Nuova scheda</Link>
                </div>
                {contenutoSchede}
            </div>
        </div>
    );
}