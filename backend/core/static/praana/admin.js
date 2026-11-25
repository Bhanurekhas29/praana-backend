// Tab title: "Praana | <page>" instead of Django's "<page> | Praana admin".
(function () {
  var title = document.title.replace(/^\s+/, '');
  title = title.replace(/\s*\|\s*Praana admin\s*$/, '').replace(/ to change$/, '').replace(/^Select /, 'Select ');
  document.title = 'Praana | ' + (title || 'Admin');
})();
