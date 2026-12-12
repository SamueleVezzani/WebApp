export const AREE = ["Ingegneria", "Informatica", "Matematica", "Fisica",
    "Economia", "Medicina", "Giurisprudenza", "Altro"];

export async function apiFetch(endpoint, options = {}) {
    const isFormData = options.body instanceof FormData;
    const res = await fetch(endpoint, {
        ...options,
        credentials: "include",
        headers: {
            ...(isFormData ? {} : { "Content-Type": "application/json" }),
            ...options.headers,
        },
    });

    const rawText = await res.text();
    let data = null;
    if (rawText) {
        try {
            data = JSON.parse(rawText);
        } catch {
            data = null;
        }
    }

    if (!res.ok) {
        throw new Error((data && data.error) || rawText || `Errore ${res.status}`);
    }
    return data ?? {}; // Nullish Coalescing
}
