import React from 'react';
import TaskItem from './TaskItem';

export default function TaskList({ tasks, onToggleComplete, onEdit, onDelete, loading }) {
  if (loading && tasks.length === 0) {
    return (
      <div className="task-list-empty">
        <p>Загрузка списка задач...</p>
      </div>
    );
  }

  if (tasks.length === 0) {
    return (
      <div className="task-list-empty">
        <p>Нет задач, соответствующих выбранным критериям.</p>
        <span className="empty-hint">Добавьте новую задачу выше или заполните БД через CLI команду <code>python cli.py seed</code></span>
      </div>
    );
  }

  return (
    <div className="task-list">
      {tasks.map((task) => (
        <TaskItem
          key={task.id}
          task={task}
          onToggleComplete={onToggleComplete}
          onEdit={onEdit}
          onDelete={onDelete}
        />
      ))}
    </div>
  );
}
