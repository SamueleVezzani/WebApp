// App
function App() {
    const [user, setUser] = useState(null);
    const [loading, setLoading] = useState(true);
    const navigate = useNavigate();
    const openSheet = (id) => navigate(`/sheets/${id}`);

    useEffect(() => {
        apiFetch("/api/me")
            .then((data) => setUser(data.user))
            .catch(() => setUser(null))
            .finally(() => setLoading(false));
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

    if (loading) {
        return <div className="container py-5 text-center">Caricamento...</div>;
    }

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

    // pagine riservate: senza utente mostra il login
    const protect = (element) => {
        if (user) {
            return element;
        }
        return authPage("login", false);
    };

    return (
        <div className="d-flex flex-column min-vh-100">
            <Navbar user={user} onLogout={handleLogout} />
            <main className="container pb-5" style={{ minHeight: "60vh" }}>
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
                            onSuccess={(newId) => navigate(`/sheets/${newId}`)}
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
