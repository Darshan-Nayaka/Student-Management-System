// Student Management System - small UI helpers (no framework needed)
document.addEventListener('DOMContentLoaded', function () {
  // 1. Show flash messages as toasts
  document.querySelectorAll('.toast').forEach(function (el) {
    new bootstrap.Toast(el, { delay: 5000 }).show();
  });

  // 2. Mobile sidebar toggle
  var sidebar = document.getElementById('sidebar');
  var backdrop = document.getElementById('backdrop');
  var toggle = document.getElementById('sidebarToggle');
  function setSidebar(open) {
    if (!sidebar) return;
    sidebar.classList.toggle('open', open);
    backdrop.classList.toggle('show', open);
  }
  if (toggle) toggle.addEventListener('click', function () { setSidebar(!sidebar.classList.contains('open')); });
  if (backdrop) backdrop.addEventListener('click', function () { setSidebar(false); });

  // 3. Delete confirmation dialog (any button with data-delete-url)
  var deleteModalEl = document.getElementById('deleteModal');
  if (deleteModalEl) {
    var deleteModal = new bootstrap.Modal(deleteModalEl);
    document.querySelectorAll('[data-delete-url]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        document.getElementById('deleteForm').action = btn.dataset.deleteUrl;
        document.getElementById('deleteName').textContent = btn.dataset.deleteName;
        deleteModal.show();
      });
    });
  }

  // 4. Edit department dialog
  var editModalEl = document.getElementById('editDeptModal');
  if (editModalEl) {
    var editModal = new bootstrap.Modal(editModalEl);
    document.querySelectorAll('[data-edit-url]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        document.getElementById('editDeptForm').action = btn.dataset.editUrl;
        document.getElementById('editName').value = btn.dataset.name;
        document.getElementById('editCode').value = btn.dataset.code;
        document.getElementById('editDesc').value = btn.dataset.description;
        editModal.show();
      });
    });
  }
});
