// importa le librerie e le espone come globali, così i file .jsx caricati da Babel possono usarle senza import.
import React, { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Routes, Route, Navigate, Link, useNavigate, useParams, } from "react-router";

Object.assign(window, {
    React, useState, useEffect, createRoot,
    BrowserRouter, Routes, Route, Navigate, Link, useNavigate, useParams,
});
