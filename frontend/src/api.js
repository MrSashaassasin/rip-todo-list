const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export function getToken() {
  return localStorage.getItem('token');
}

export function setToken(token) {
  if (token) {
    localStorage.setItem('token', token);
  } else {
    localStorage.removeItem('token');
  }
}

export function getCurrentUser() {
  const userStr = localStorage.getItem('user');
  try {
    return userStr ? JSON.parse(userStr) : null;
  } catch {
    return null;
  }
}

export function setCurrentUser(user) {
  if (user) {
    localStorage.setItem('user', JSON.stringify(user));
  } else {
    localStorage.removeItem('user');
  }
}

async function request(endpoint, options = {}) {
  const url = `${API_BASE}${endpoint}`;
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {})
  };

  const token = getToken();
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const response = await fetch(url, {
    ...options,
    headers
  });

  if (response.status === 401) {
    // Токен истек или невалиден
    setToken(null);
    setCurrentUser(null);
    window.dispatchEvent(new Event('auth:unauthorized'));
  }

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    const errorMsg = data && (data.detail || data.message) 
      ? (typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail))
      : `Ошибка сервера (${response.status})`;
    throw new Error(errorMsg);
  }

  return data;
}

export const api = {
  // Авторизация
  auth: {
    login: async (username, password) => {
      const data = await request('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify({ username, password })
      });
      setToken(data.access_token);
      setCurrentUser(data.user);
      return data;
    },

    register: async (username, email, password) => {
      const data = await request('/api/auth/register', {
        method: 'POST',
        body: JSON.stringify({ username, email, password })
      });
      setToken(data.access_token);
      setCurrentUser(data.user);
      return data;
    },

    getMe: async () => {
      return await request('/api/auth/me');
    },

    logout: () => {
      setToken(null);
      setCurrentUser(null);
    }
  },

  // Задачи
  tasks: {
    getAll: async (params = {}) => {
      const query = new URLSearchParams();
      if (params.status && params.status !== 'all') query.append('status', params.status);
      if (params.priority && params.priority !== 'all') query.append('priority', params.priority);
      if (params.search) query.append('search', params.search);

      const qs = query.toString();
      return await request(`/api/tasks${qs ? `?${qs}` : ''}`);
    },

    getById: async (id) => {
      return await request(`/api/tasks/${id}`);
    },

    create: async (taskData) => {
      return await request('/api/tasks', {
        method: 'POST',
        body: JSON.stringify(taskData)
      });
    },

    update: async (id, taskData) => {
      return await request(`/api/tasks/${id}`, {
        method: 'PUT',
        body: JSON.stringify(taskData)
      });
    },

    delete: async (id) => {
      return await request(`/api/tasks/${id}`, {
        method: 'DELETE'
      });
    },

    clearCompleted: async () => {
      return await request('/api/tasks/clear-completed', {
        method: 'POST'
      });
    }
  }
};
