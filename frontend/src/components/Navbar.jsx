import React from 'react';

export default function Navbar({ user, onLogout, isWsConnected }) {
  return (
    <header className="navbar">
      <div className="navbar-container">
        <div className="navbar-brand">
          <span className="brand-logo">✓</span>
          <span className="brand-title">Менеджер задач</span>
          <span className="brand-course">Лабораторная работа РИП</span>
        </div>

        <div className="navbar-actions">
          <div className={`ws-badge ${isWsConnected ? 'connected' : 'disconnected'}`} title="Статус WebSocket соединения">
            <span className="status-dot"></span>
            {isWsConnected ? 'Сокет: Онлайн' : 'Сокет: Переподключение'}
          </div>

          {user && (
            <div className="user-profile">
              <span className="user-name">Студент: <strong>{user.username}</strong></span>
              <button onClick={onLogout} className="btn-logout" title="Выйти из аккаунта">
                Выйти
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
