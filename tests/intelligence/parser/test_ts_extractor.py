"""Tests for TypeScript & JavaScript Symbol Extractor using Tree-sitter AST."""

from pathlib import Path

from sdat.intelligence.models import SymbolKind
from sdat.intelligence.parser.ts_extractor import TypeScriptSymbolExtractor


def test_ts_extractor_implements_protocol_and_availability():
    extractor = TypeScriptSymbolExtractor()
    assert extractor.language_id == "typescript"
    assert ".ts" in extractor.file_extensions
    assert ".tsx" in extractor.file_extensions
    assert ".js" in extractor.file_extensions
    assert extractor.available is True


def test_ts_classes_interfaces_and_methods(tmp_path: Path):
    code = """
import { BaseService } from './base';
import axios from 'axios';

export interface User {
    id: string;
    email: string;
}

export class UserService extends BaseService {
    constructor(private db: any) {
        super();
    }

    async getUser(id: string): Promise<User> {
        const res = await this.db.query('SELECT * FROM users');
        return res;
    }

    static validateEmail(email: string): boolean {
        return email.includes('@');
    }
}

export const formatUser = (user: User) => user.email.toLowerCase();
"""
    f = tmp_path / "service.ts"
    f.write_text(code, encoding="utf-8")

    extractor = TypeScriptSymbolExtractor()
    res = extractor.extract_file(f, module_prefix="service")

    assert not res.has_errors
    symbols_by_name = {s.name: s for s in res.symbols}

    # 1. Interface
    assert "User" in symbols_by_name
    assert symbols_by_name["User"].kind == SymbolKind.INTERFACE
    assert symbols_by_name["User"].fully_qualified_name == "service.User"

    # 2. Class
    assert "UserService" in symbols_by_name
    assert symbols_by_name["UserService"].kind == SymbolKind.CLASS
    assert "BaseService" in symbols_by_name["UserService"].base_classes

    # 3. Method
    assert "getUser" in symbols_by_name
    get_user = symbols_by_name["getUser"]
    assert get_user.kind == SymbolKind.METHOD
    assert get_user.is_async is True
    assert get_user.fully_qualified_name == "service.UserService.getUser"

    # 4. Static Method
    assert "validateEmail" in symbols_by_name
    val_email = symbols_by_name["validateEmail"]
    assert val_email.kind == SymbolKind.STATIC_METHOD

    # 5. Arrow Function
    assert "formatUser" in symbols_by_name
    assert symbols_by_name["formatUser"].kind == SymbolKind.FUNCTION

    # 6. Dependencies
    dep_symbols = {d.import_alias or d.imported_symbol: d for d in res.dependencies}
    assert "BaseService" in dep_symbols
    assert dep_symbols["BaseService"].is_external is False  # Relative './base'
    assert "axios" in dep_symbols
    assert dep_symbols["axios"].is_external is True

    # 7. Calls
    call_names = [c.callee_name for c in res.calls]
    assert "super" in call_names or "query" in call_names


def test_jsx_and_tsx_components(tmp_path: Path):
    code = """
import React, { useState } from 'react';

export const UserCard = ({ name, email }: { name: string; email: string }) => {
    const [active, setActive] = useState(false);
    return (
        <div className="card">
            <h2>{name}</h2>
            <button onClick={() => setActive(!active)}>Toggle</button>
        </div>
    );
};
"""
    f = tmp_path / "UserCard.tsx"
    f.write_text(code, encoding="utf-8")

    extractor = TypeScriptSymbolExtractor()
    res = extractor.extract_file(f, module_prefix="components.UserCard")

    assert not res.has_errors
    symbols_by_name = {s.name: s for s in res.symbols}
    assert "UserCard" in symbols_by_name
    assert symbols_by_name["UserCard"].kind == SymbolKind.FUNCTION

    calls = [c.callee_name for c in res.calls]
    assert "useState" in calls


def test_js_node_express_handlers(tmp_path: Path):
    code = """
const express = require('express');
const app = express();

function healthCheck(req, res) {
    res.json({ status: 'ok' });
}

app.get('/health', healthCheck);
"""
    f = tmp_path / "server.js"
    f.write_text(code, encoding="utf-8")

    extractor = TypeScriptSymbolExtractor()
    res = extractor.extract_file(f, module_prefix="server")

    assert not res.has_errors
    symbols_by_name = {s.name: s for s in res.symbols}
    assert "healthCheck" in symbols_by_name
    assert symbols_by_name["healthCheck"].kind == SymbolKind.FUNCTION

    calls = [c.callee_name for c in res.calls]
    assert "express" in calls or "get" in calls
