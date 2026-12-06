import { useState } from "react";
import { AREE, apiFetch } from "../utils";

// page 4 UploadPage
export default function UploadPage({ user, onCancel, onSuccess }) {
    let areaIniziale = "";
    if (user && user.area) {
        areaIniziale = user.area;
    }

    const [title, setTitle] = useState("");
    const [area, setArea] = useState(areaIniziale);
    const [subject, setSubject] = useState("");
    const [category, setCategory] = useState("esercizi_pratici");
    const [difficulty, setDifficulty] = useState("base");
    const [hasSolutions, setHasSolutions] = useState("false");
    const [isScanned, setIsScanned] = useState("false");
    const [keywords, setKeywords] = useState("");
    const [description, setDescription] = useState("");
    const [file, setFile] = useState(null);
    const [solutionFile, setSolutionFile] = useState(null);

    const [submitting, setSubmitting] = useState(false);
    const [error, setError] = useState(null);

    async function handleSubmit(event) {
        event.preventDefault();
        setError(null);

        if (!file) {
            setError("Seleziona un file PDF da caricare.");
            return;
        }

        const formData = new FormData();
        formData.append("file", file);
        formData.append("title", title.trim());
        formData.append("area", area.trim());
        formData.append("subject", subject.trim());
        formData.append("category", category.trim());
        formData.append("difficulty", difficulty);
        formData.append("has_solutions", hasSolutions);
        formData.append("is_scanned", isScanned);
        if (hasSolutions === "true" && solutionFile) {
            formData.append("solution_file", solutionFile);
        }
        if (keywords.trim()) {
            formData.append("keywords", keywords.trim());
        }
        if (description.trim()) {
            formData.append("description", description.trim());
        }

        setSubmitting(true);
        try {
            const created = await apiFetch("/api/sheets/upload", {
                method: "POST",
                body: formData,
            });
            onSuccess(created.id);
        } catch (err) {
            setError(err.message);
        } finally {
            setSubmitting(false);
        }
    }

    let boxErroreUpload = null;
    if (error) {
        boxErroreUpload = <div className="alert alert-danger py-2">{error}</div>;
    }

    let testoBottoneUpload = "Carica scheda";
    if (submitting) {
        testoBottoneUpload = "Caricamento...";
    }

    return (
        <div className="row justify-content-center">
            <div className="col-lg-7">
                <div className="card shadow-sm">
                    <div className="card-body p-4">
                        <h4 className="mb-3">Carica una nuova scheda (PDF)</h4>

                        {boxErroreUpload}

                        <form onSubmit={handleSubmit}>
                            <div className="mb-3">
                                <label className="form-label" htmlFor="title">Titolo *</label>
                                <input
                                    id="title"
                                    type="text"
                                    className="form-control"
                                    maxLength={200}
                                    value={title}
                                    onChange={(e) => setTitle(e.target.value)}
                                    required
                                />
                            </div>

                            <div className="row g-3 mb-3">
                                <div className="col-md-6">
                                    <label className="form-label" htmlFor="area">Area di studio *</label>
                                    <select
                                        id="area"
                                        className="form-select"
                                        value={area}
                                        onChange={(e) => setArea(e.target.value)}
                                        required
                                    >
                                        <option value="">Seleziona un'area...</option>
                                        {AREE.map((area) => <option key={area} value={area}>{area}</option>)}
                                    </select>
                                </div>

                                <div className="col-md-6">
                                    <label className="form-label" htmlFor="subject">Materia *</label>
                                    <input
                                        id="subject"
                                        type="text"
                                        className="form-control"
                                        placeholder="Es. Analisi 1, Algoritmi..."
                                        maxLength={100}
                                        value={subject}
                                        onChange={(e) => setSubject(e.target.value)}
                                        required
                                    />
                                </div>
                            </div>

                            <div className="row g-3 mb-3">
                                <div className="col-md-6">
                                    <label className="form-label" htmlFor="category">Categoria *</label>
                                    <select
                                        id="category"
                                        className="form-select"
                                        value={category}
                                        onChange={(e) => setCategory(e.target.value)}
                                        required
                                    >
                                        <option value="esercizi_pratici">Esercizi pratici</option>
                                        <option value="simulazione_esame">Simulazione esame</option>
                                        <option value="domande_ripasso">Domande di ripasso</option>
                                    </select>
                                </div>

                                <div className="col-md-6">
                                    <label className="form-label" htmlFor="difficulty">Difficoltà *</label>
                                    <select
                                        id="difficulty"
                                        className="form-select"
                                        value={difficulty}
                                        onChange={(e) => setDifficulty(e.target.value)}
                                        required
                                    >
                                        <option value="base">Base</option>
                                        <option value="medio">Medio</option>
                                        <option value="esame">Esame</option>
                                    </select>
                                </div>
                            </div>

                            <div className="row g-3 mb-3">
                                <div className="col-md-6">
                                    <label className="form-label" htmlFor="hasSolutions">Contiene soluzioni? *</label>
                                    <select
                                        id="hasSolutions"
                                        className="form-select"
                                        value={hasSolutions}
                                        onChange={(e) => {
                                            setHasSolutions(e.target.value);
                                            setSolutionFile(null);
                                        }}
                                    >
                                        <option value="false">No (solo tracce)</option>
                                        <option value="true">Sì (con soluzioni)</option>
                                    </select>
                                </div>

                                <div className="col-md-6">
                                    <label className="form-label" htmlFor="isScanned">È scannerizzato? *</label>
                                    <select
                                        id="isScanned"
                                        className="form-select"
                                        value={isScanned}
                                        onChange={(e) => setIsScanned(e.target.value)}
                                    >
                                        <option value="false">No (PDF digitale)</option>
                                        <option value="true">Sì (scansione)</option>
                                    </select>
                                </div>
                            </div>

                            <div className="mb-3">
                                <label className="form-label" htmlFor="keywords">Parole chiave (opzionale)</label>
                                <input
                                    id="keywords"
                                    type="text"
                                    className="form-control"
                                    maxLength={255}
                                    placeholder="Es. integrali, limiti, grafi"
                                    value={keywords}
                                    onChange={(e) => setKeywords(e.target.value)}
                                />
                            </div>

                            <div className="mb-3">
                                <label className="form-label" htmlFor="description">Breve descrizione (opzionale, max 100 caratteri)</label>
                                <input
                                    id="description"
                                    type="text"
                                    className="form-control"
                                    maxLength={100}
                                    value={description}
                                    onChange={(e) => setDescription(e.target.value)}
                                />
                                <small className="text-muted">{description.length}/100</small>
                            </div>

                            <div className="mb-4">
                                <label className="form-label" htmlFor="file">File PDF *</label>
                                <input
                                    id="file"
                                    type="file"
                                    accept=".pdf,application/pdf"
                                    className="form-control"
                                    onChange={(e) => {
                                        if (e.target.files && e.target.files[0]) {
                                            setFile(e.target.files[0]);
                                        } else {
                                            setFile(null);
                                        }
                                    }}
                                    required
                                />
                            </div>

                            {hasSolutions === "true" && (
                                <div className="mb-4">
                                    <label className="form-label" htmlFor="solutionFile">
                                        PDF delle soluzioni (opzionale)
                                    </label>
                                    <input
                                        id="solutionFile"
                                        type="file"
                                        accept=".pdf,application/pdf"
                                        className="form-control"
                                        onChange={(e) => setSolutionFile(e.target.files?.[0] || null)}
                                    />
                                    <small className="text-muted">
                                        Lascia vuoto se le soluzioni sono già nel PDF principale.
                                    </small>
                                </div>
                            )}

                            <div className="d-flex justify-content-end gap-2">
                                <button
                                    type="button"
                                    className="btn btn-outline-secondary"
                                    onClick={onCancel}
                                    disabled={submitting}
                                >
                                    Annulla
                                </button>
                                <button
                                    type="submit"
                                    className="btn btn-primary"
                                    disabled={submitting}
                                >
                                    {testoBottoneUpload}
                                </button>
                            </div>
                        </form>
                    </div>
                </div>
            </div>
        </div>
    );
}
