/* Site search for the static copy. WordPress answered this box on a results
   page; here the matches are listed under it, from search-index.json. */
;(function () {
  var forms = document.querySelectorAll('form[role="search"]')
  if (!forms.length) return
  var root = document.currentScript.src.replace(/[^/]*$/, '')
  var entries

  function load() {
    entries =
      entries ||
      fetch(root + 'search-index.json').then(function (r) {
        return r.json()
      })
    return entries
  }
  function show(form, query, found) {
    var box = form.parentNode.querySelector('.ffc-search-results')
    if (!box) {
      box = document.createElement('div')
      box.className = 'ffc-search-results'
      box.setAttribute('role', 'status')
      box.style.cssText = 'clear:both;margin-top:14px;line-height:1.6'
      form.insertAdjacentElement('afterend', box)
    }
    box.textContent = found.length ? 'Pages that mention "' + query + '":' : 'No pages mention "' + query + '".'
    var list = document.createElement('ul')
    found.forEach(function (e) {
      var item = document.createElement('li')
      var link = document.createElement('a')
      link.href = root + e.url
      link.textContent = e.title
      item.appendChild(link)
      list.appendChild(item)
    })
    box.appendChild(list)
  }
  forms.forEach(function (form) {
    form.addEventListener('submit', function (event) {
      event.preventDefault()
      var query = form.querySelector('input[name="s"]').value.trim()
      var words = query.toLowerCase().split(/\s+/).filter(Boolean)
      if (!words.length) return
      load().then(function (all) {
        show(
          form,
          query,
          all.filter(function (e) {
            var text = (e.title + ' ' + e.text).toLowerCase()
            return words.every(function (w) {
              return text.indexOf(w) >= 0
            })
          })
        )
      })
    })
  })
})()
