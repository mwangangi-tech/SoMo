def theme_mode(request):
    theme = request.session.get('theme', 'light')
    return {'theme': theme}