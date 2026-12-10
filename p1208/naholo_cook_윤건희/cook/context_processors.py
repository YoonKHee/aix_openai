"""모든 페이지 템플릿에서 {{ cart_count }} 를 쓸 수 있게 해 줌 (헤더 장바구니 숫자)"""


def cart_count(request):
    cart = request.session.get('cart', {}) if hasattr(request, 'session') else {}
    return {'cart_count': sum(cart.values())}
