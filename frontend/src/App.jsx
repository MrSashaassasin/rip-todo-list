import React, { useState, useEffect, useCallback, useRef } from 'react';
import Navbar from './components/Navbar';
import AuthForm from './components/AuthForm';
import TaskForm from './components/TaskForm';
import FilterBar from './components/FilterBar';
import TaskList from './components/TaskList';
import TaskEditModal from './components/TaskEditModal';
import { api, getToken, getCurrentUser, setCurrentUser } from './api';
import { useTaskWebSocket } from './useWebSocket';
import './App.css';

export default function App() {
  const [user, setUser] = useState(() => getCurrentUser());
  const userRef = useRef(user);
  useEffect(() => {
    userRef.current = user;
  }, [user]);
  const [tasks, setTasks] = useState([]);
  const [loading, setLoading] = useState(false);
  const [errorBanner, setErrorBanner] = useState('');
  const [editingTask, setEditingTask] = useState(null);

  // Фильтры
  const [statusFilter, setStatusFilter] = useState('all');
  const [priorityFilter, setPriorityFilter] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');

  // Загрузка задач с бэкенда
  const fetchTasks = useCallback(async () => {
    if (!getToken()) return;
    setLoading(true);
    try {
      const data = await api.tasks.getAll();
      setTasks(data);
      setErrorBanner('');
    } catch (err) {
      setErrorBanner(err.message || 'Ошибка загрузки задач');
    } finally {
      setLoading(false);
    }
  }, []);

  // Первоначальная загрузка и проверка авторизации
  useEffect(() => {
    const token = getToken();
    if (token) {
      api.auth.getMe()
        .then((userData) => {
          setUser(userData);
          setCurrentUser(userData);
          fetchTasks();
        })
        .catch(() => {
          api.auth.logout();
          setUser(null);
        });
    }

    const handleUnauthorized = () => {
      setUser(null);
      setTasks([]);
    };

    window.addEventListener('auth:unauthorized', handleUnauthorized);
    return () => window.removeEventListener('auth:unauthorized', handleUnauthorized);
  }, [fetchTasks]);

  // Обработчик WebSocket событий (Real-Time обновление)
  const handleWebSocketEvent = useCallback((payload) => {
    const { event, data } = payload || {};
    if (!event) return;

    const activeUser = userRef.current;
    if (!activeUser) return;
    if (data && data.user_id && data.user_id !== activeUser.id) return;

    if (event === 'task_created') {
      setTasks((prev) => {
        // Проверяем, нет ли уже этой задачи в списке
        if (prev.some((t) => t.id === data.id)) return prev;
        return [data, ...prev];
      });
    } else if (event === 'task_updated') {
      setTasks((prev) =>
        prev.map((t) => (t.id === data.id ? { ...t, ...data } : t))
      );
    } else if (event === 'task_deleted') {
      setTasks((prev) => prev.filter((t) => t.id !== data.id));
    } else if (event === 'tasks_cleared') {
      setTasks((prev) => prev.filter((t) => !t.is_completed));
    } else if (event === 'tasks_seeded') {
      // При наполнении тестовыми данными перезапрашиваем актуальный список
      fetchTasks();
    }
  }, [fetchTasks]);

  // Подключение к WebSocket
  const { isConnected: isWsConnected } = useTaskWebSocket(handleWebSocketEvent);

  // Обработка авторизации
  const handleAuthSuccess = (authUser) => {
    setUser(authUser);
    fetchTasks();
  };

  const handleLogout = () => {
    api.auth.logout();
    setUser(null);
    setTasks([]);
  };

  // CRUD операции
  const handleAddTask = async (taskData) => {
    try {
      const created = await api.tasks.create(taskData);
      // Добавляем локально (если сокет не успел или дублируется, проверим id)
      setTasks((prev) => {
        if (prev.some((t) => t.id === created.id)) return prev;
        return [created, ...prev];
      });
    } catch (err) {
      setErrorBanner(err.message || 'Ошибка создания задачи');
    }
  };

  const handleToggleComplete = async (task) => {
    try {
      const updated = await api.tasks.update(task.id, {
        is_completed: !task.is_completed
      });
      setTasks((prev) =>
        prev.map((t) => (t.id === updated.id ? updated : t))
      );
    } catch (err) {
      setErrorBanner(err.message || 'Ошибка обновления статуса');
    }
  };

  const handleSaveEdit = async (editedData) => {
    try {
      const updated = await api.tasks.update(editedData.id, editedData);
      setTasks((prev) =>
        prev.map((t) => (t.id === updated.id ? updated : t))
      );
      setEditingTask(null);
    } catch (err) {
      setErrorBanner(err.message || 'Ошибка сохранения изменений');
    }
  };

  const handleDeleteTask = async (taskId) => {
    if (!window.confirm('Вы действительно хотите удалить эту задачу?')) return;
    try {
      await api.tasks.delete(taskId);
      setTasks((prev) => prev.filter((t) => t.id !== taskId));
    } catch (err) {
      setErrorBanner(err.message || 'Ошибка удаления задачи');
    }
  };

  const handleClearCompleted = async () => {
    if (!window.confirm('Очистить все выполненные задачи?')) return;
    try {
      await api.tasks.clearCompleted();
      setTasks((prev) => prev.filter((t) => !t.is_completed));
    } catch (err) {
      setErrorBanner(err.message || 'Ошибка очистки выполненных задач');
    }
  };

  // Фильтрация
  const filteredTasks = tasks.filter((t) => {
    if (statusFilter === 'active' && t.is_completed) return false;
    if (statusFilter === 'completed' && !t.is_completed) return false;
    if (priorityFilter !== 'all' && t.priority !== priorityFilter) return false;
    if (searchQuery.trim()) {
      const query = searchQuery.toLowerCase();
      const matchTitle = t.title.toLowerCase().includes(query);
      const matchDesc = t.description ? t.description.toLowerCase().includes(query) : false;
      if (!matchTitle && !matchDesc) return false;
    }
    return true;
  });

  const totalCount = tasks.length;
  const activeCount = tasks.filter((t) => !t.is_completed).length;
  const completedCount = tasks.filter((t) => t.is_completed).length;

  return (
    <div className="app-container">
      <Navbar
        user={user}
        onLogout={handleLogout}
        isWsConnected={isWsConnected}
      />

      <main className="main-content">
        {!user ? (
          <AuthForm onAuthSuccess={handleAuthSuccess} />
        ) : (
          <div className="dashboard">
            {errorBanner && (
              <div className="alert-error" onClick={() => setErrorBanner('')}>
                <span>{errorBanner}</span>
                <span className="alert-dismiss">✕</span>
              </div>
            )}

            <TaskForm onAddTask={handleAddTask} loading={loading} />

            <div className="tasks-section">
              <FilterBar
                statusFilter={statusFilter}
                onStatusChange={setStatusFilter}
                priorityFilter={priorityFilter}
                onPriorityChange={setPriorityFilter}
                searchQuery={searchQuery}
                onSearchChange={setSearchQuery}
                onClearCompleted={handleClearCompleted}
                totalCount={totalCount}
                activeCount={activeCount}
                completedCount={completedCount}
              />

              <TaskList
                tasks={filteredTasks}
                onToggleComplete={handleToggleComplete}
                onEdit={setEditingTask}
                onDelete={handleDeleteTask}
                loading={loading}
              />
            </div>
          </div>
        )}
      </main>

      {editingTask && (
        <TaskEditModal
          task={editingTask}
          onSave={handleSaveEdit}
          onClose={() => setEditingTask(null)}
        />
      )}

      <footer className="footer">
        <p>Архитектура клиент-сервер (REST API + WebSockets + React SPA) • МГТУ им. Н.Э. Баумана</p>
      </footer>
    </div>
  );
}
