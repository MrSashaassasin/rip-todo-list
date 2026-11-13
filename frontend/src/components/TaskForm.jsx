import React, { useState } from 'react';

export default function TaskForm({ onAddTask, loading }) {
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [priority, setPriority] = useState('medium');
  const [deadline, setDeadline] = useState('');
  const [isExpanded, setIsExpanded] = useState(false);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!title.trim()) return;

    onAddTask({
      title: title.trim(),
      description: description.trim() || null,
      priority,
      deadline: deadline ? new Date(deadline).toISOString() : null
    });

    setTitle('');
    setDescription('');
    setPriority('medium');
    setDeadline('');
    setIsExpanded(false);
  };

  return (
    <div className="task-form-card">
      <h3 className="section-title">Новая задача</h3>
      <form onSubmit={handleSubmit} className="task-form">
        <div className="form-row">
          <input
            type="text"
            className="input-title"
            placeholder="Что нужно сделать? (например: Подготовиться к защите РИП)"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            onFocus={() => setIsExpanded(true)}
            required
          />
        </div>

        {isExpanded && (
          <>
            <div className="form-row">
              <textarea
                className="input-description"
                placeholder="Подробное описание задачи (необязательно)..."
                rows={2}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
              />
            </div>

            <div className="form-row form-meta-row">
              <div className="meta-group">
                <label>Приоритет:</label>
                <select
                  value={priority}
                  onChange={(e) => setPriority(e.target.value)}
                  className="select-priority"
                >
                  <option value="low">Низкий</option>
                  <option value="medium">Средний</option>
                  <option value="high">Высокий</option>
                </select>
              </div>

              <div className="meta-group">
                <label>Дедлайн:</label>
                <input
                  type="date"
                  className="input-date"
                  value={deadline}
                  onChange={(e) => setDeadline(e.target.value)}
                />
              </div>

              <div className="form-actions">
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={() => setIsExpanded(false)}
                >
                  Свернуть
                </button>
                <button
                  type="submit"
                  className="btn-primary"
                  disabled={loading || !title.trim()}
                >
                  {loading ? 'Добавление...' : 'Добавить задачу'}
                </button>
              </div>
            </div>
          </>
        )}

        {!isExpanded && (
          <div className="form-actions-collapsed">
            <button
              type="submit"
              className="btn-primary"
              disabled={loading || !title.trim()}
            >
              Добавить
            </button>
          </div>
        )}
      </form>
    </div>
  );
}
