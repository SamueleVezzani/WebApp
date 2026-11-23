import {useState} from "react";
import {BrowserRouter, Routes, Route, Navigate} from "react-router-dom";
import Layout from "./components/Layout";
import Home from "./pages/Home";
import Login from "./pages/Login";
import Register from "./pages/Register";
import Catalogue from "./pages/Catalogue";

function App() {
    // State dell'utente autenticato: quando cambia, React aggiorna l'interfaccia
    const [user, setUser] = useState(null);
    const isAuthenticated = Boolean(user);

    // Handler di eventi passati tramite props ai componenti figli
    const handleLogin = (userData) => {
        setUser(userData);
    };

    const handleLogout = () => {
        setUser(null);
    };

    return (
        <BrowserRouter>
            <Routes>
                <Route
                    element={
                        <Layout
                            isAuthenticated={isAuthenticated}
                            onLogout={handleLogout}
                        />
                    }
                >
                    {/* Pagina pubblica */}
                    <Route
                        path="/"
                        element={<Home isAuthenticated={isAuthenticated}/>}
                    />

                    {/* Accesso e registrazione: se già autenticato, reindirizza a /catalogue */}
                    <Route
                        path="/login"
                        element={
                            isAuthenticated ? (
                                <Navigate to="/catalogue"/>
                            ) : (
                                <Login onLogin={handleLogin}/>
                            )
                        }
                    />

                    <Route
                        path="/register"
                        element={
                            isAuthenticated ? (
                                <Navigate to="/catalogue"/>
                            ) : (
                                <Register onRegister={handleLogin}/>
                            )
                        }
                    />

                    {/* Catalogo riservato agli utenti autenticati */}
                    <Route
                        path="/catalogue"
                        element={
                            isAuthenticated ? <Catalogue/> : <Navigate to="/login"/>
                        }
                    />

                    {/* Qualsiasi altra rotta riporta alla Home */}
                    <Route path="*" element={<Navigate to="/"/>}/>
                </Route>
            </Routes>
        </BrowserRouter>
    );
}

export default App;