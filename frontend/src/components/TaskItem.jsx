import React from 'react';

const PRIORITY_LABELS = {
  low: { text: 'Низкий', className: 'prio-low' },
  medium: { text: 'Средний', className: 'prio-medium' },
  high: { text: 'Высокий', className: 'prio-high' }
};

export default function TaskItem({ task, onToggleComplete, onEdit, onDelete }) {
  const prio = PRIORITY_LABELS[task.priority] || PRIORITY_LABELS.medium;

  const formatDate = (dateStr) => {
    if (!dateStr) return null;
    const d = new Date(dateStr);
    return d.toLocaleDateString('ru-RU', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric'
    });
  };

  return (
    <div className={`task-item ${task.is_completed ? 'completed' : ''}`}>
      <div className="task-checkbox-col">
        <input
          type="checkbox"
          id={`task-${task.id}`}
          checked={task.is_completed}
          onChange={() => onToggleComplete(task)}
          className="task-checkbox"
        />
      </div>

      <div className="task-content">
        <div className="task-header-row">
          <label htmlFor={`task-${task.id}`} className="task-title">
            {task.title}
          </label>
          <span className={`priority-badge ${prio.className}`}>
            {prio.text}
          </span>
        </div>

        {task.description && (
          <p className="task-desc">{task.description}</p>
        )}

        <div className="task-footer">
          {task.deadline && (
            <span className="task-deadline">
              Срок: {formatDate(task.deadline)}
            </span>
          )}
          <span className="task-id">ID: #{task.id}</span>
        </div>
      </div>

      <div className="task-actions">
        <button
          onClick={() => onEdit(task)}
          className="btn-icon"
          title="Редактировать задачу"
        >
          Ред.
        </button>
        <button
          onClick={() => onDelete(task.id)}
          className="btn-icon btn-icon-delete"
          title="Удалить задачу"
        >
          Удалить
        </button>
      </div>
    </div>
  );
}
