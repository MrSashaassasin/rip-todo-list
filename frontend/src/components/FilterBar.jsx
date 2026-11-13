import React from 'react';

export default function FilterBar({
  statusFilter,
  onStatusChange,
  priorityFilter,
  onPriorityChange,
  searchQuery,
  onSearchChange,
  onClearCompleted,
  totalCount,
  activeCount,
  completedCount
}) {
  return (
    <div className="filter-bar">
      <div className="filter-controls">
        <div className="status-tabs">
          <button
            className={`tab-btn ${statusFilter === 'all' ? 'active' : ''}`}
            onClick={() => onStatusChange('all')}
          >
            Все ({totalCount})
          </button>
          <button
            className={`tab-btn ${statusFilter === 'active' ? 'active' : ''}`}
            onClick={() => onStatusChange('active')}
          >
            Активные ({activeCount})
          </button>
          <button
            className={`tab-btn ${statusFilter === 'completed' ? 'active' : ''}`}
            onClick={() => onStatusChange('completed')}
          >
            Выполненные ({completedCount})
          </button>
        </div>

        <div className="filter-selects">
          <select
            value={priorityFilter}
            onChange={(e) => onPriorityChange(e.target.value)}
            className="filter-priority-select"
          >
            <option value="all">Все приоритеты</option>
            <option value="low">Низкий</option>
            <option value="medium">Средний</option>
            <option value="high">Высокий</option>
          </select>

          <input
            type="text"
            placeholder="Поиск по названию..."
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
            className="input-search"
          />
        </div>
      </div>

      <div className="filter-actions">
        {completedCount > 0 && (
          <button
            onClick={onClearCompleted}
            className="btn-danger-outline"
            title="Удалить все отмеченные выполненными задачи"
          >
            Очистить выполненные ({completedCount})
          </button>
        )}
      </div>
    </div>
  );
}
