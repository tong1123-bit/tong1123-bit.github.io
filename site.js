(function () {
  var language = 'en';
  try { if (localStorage.getItem('aaron-portfolio-language') === 'zh') language = 'zh'; } catch (_) {}
  function setLanguage(code) {
    language = code === 'zh' ? 'zh' : 'en';
    document.documentElement.lang = language === 'zh' ? 'zh-Hant' : 'en';
    document.title = document.documentElement.dataset[language === 'zh' ? 'titleZh' : 'titleEn'];
    ['en','zh'].forEach(function(id) {
      var button=document.getElementById(id);
      if(button)button.setAttribute('aria-pressed', String(id===language));
    });
    try { localStorage.setItem('aaron-portfolio-language',language); } catch (_) {}
  }
  document.getElementById('en').addEventListener('click',function(){setLanguage('en')});
  document.getElementById('zh').addEventListener('click',function(){setLanguage('zh')});
  setLanguage(language);
})();
