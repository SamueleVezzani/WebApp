import { useState, useEffect } from "react";
import { Routes, Route, Navigate, useNavigate } from "react-router";
import { apiFetch } from "./utils";
import Navbar from "./components/Navbar";
import Footer from "./components/Footer";
import HomePage from "./pages/HomePage";
import Catalogue from "./pages/Catalogue";
import DetailsRoute from "./pages/SheetDetails";
import AuthPage from "./pages/AuthPage";
import UploadPage from "./pages/UploadPage";
import ProfilePage from "./pages/ProfilePage";

export default function App() {
    const [user, setUser] = useState(null);
    const [authLoading, setAuthLoading] = useState(true);
    const navigate = useNavigate();

    useEffect(() => {
        apiFetch("/api/me")
            .then((data) => setUser(data.user))
            .catch(() => setUser(null))
            .finally(() => setAuthLoading(false));
    }, []);

    const handleLogout = async () => {
        try {
            await apiFetch("/api/logout", { method: "POST" });
        } catch {
            // ignora eventuali errori se la sessione era già scaduta
        } finally {
            setUser(null);
            navigate("/");
        }
    };

    const authPage = (mode, isAuthUrl) => (
        <AuthPage
            initialMode={mode}
            onSwitchMode={(nextMode) => {
                if (isAuthUrl) navigate(`/${nextMode}`);
            }}
            onSuccess={(loggedUser) => {
                setUser(loggedUser);
                if (isAuthUrl) navigate("/");
            }}
        />
    );

    const protect = (element) => {
        if (authLoading) {
            return <div className="py-5 text-center text-muted">Verifica sessione...</div>;
        }
        if (user) {
            return element;
        }
        return authPage("login", false);
    };

    return (
        <div className="d-flex flex-column min-vh-100">
            <Navbar user={user} onLogout={handleLogout} />
            <main className="container pb-5 flex-grow-1" style={{ minHeight: "60vh" }}>
                <Routes>
                    <Route path="/" element={<HomePage user={user} />} />
                    <Route path="/sheets" element={<Catalogue />} />
                    <Route path="/sheets/:id" element={<DetailsRoute user={user} />} />
                    <Route path="/login" element={authPage("login", true)} />
                    <Route path="/register" element={authPage("register", true)} />
                    <Route path="/upload" element={protect(
                        <UploadPage
                            user={user}
                            onCancel={() => navigate("/sheets")}
                            onSuccess={(newId) => navigate(newId ? `/sheets/${newId}` : "/sheets")}
                        />
                    )} />
                    <Route path="/me/profile" element={protect(
                        <ProfilePage
                            user={user}
                            onUserUpdate={setUser}
                            onAccountDeleted={() => {
                                setUser(null);
                                navigate("/");
                            }}
                        />
                    )} />
                    <Route path="*" element={<Navigate to="/" replace />} />
                </Routes>
            </main>
            <Footer />
        </div>
    );
}