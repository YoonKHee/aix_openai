from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from .models import Product, CartItem, Order, OrderItem


def shop(request):
    products = Product.objects.all().order_by('-created_at')

    ptype = request.GET.get('type', '')          # grocery / mealkit
    q = request.GET.get('q', '').strip()         # 검색어 (레시피의 "밀키트로 구매"에서도 넘어옴)
    servings = request.GET.get('servings', '')   # 인원수
    sale = request.GET.get('sale', '')           # 할인 상품만
    items = request.GET.get('items', '')         # 레시피의 "부족한 재료 구매"에서 넘어온 재료 (쉼표)
    item_list = [i.strip() for i in items.split(',') if i.strip()]

    if ptype:
        products = products.filter(type=ptype)
    if q:
        products = products.filter(Q(name__icontains=q) | Q(recipe__title__icontains=q))
    if servings:
        products = products.filter(servings=servings)
    if sale:
        products = products.filter(sale_price__isnull=False)
    if item_list:
        cond = Q()
        for name in item_list:
            cond |= Q(name__icontains=name) | Q(ingredient__name__icontains=name)
        products = products.filter(type='grocery').filter(cond)

    return render(request, 'shop.html', {
        'products': products,
        'ptype': ptype,
        'q': q,
        'servings': servings,
        'sale': sale,
        'items': items,
        'item_list': item_list,
    })


def product_detail(request, pid):
    product = get_object_or_404(Product, id=pid)
    return render(request, 'sdetail.html', {'product': product})


@login_required
def cart(request):
    items = CartItem.objects.filter(user=request.user).select_related('product')
    total = sum(i.subtotal for i in items)
    return render(request, 'scart.html', {'items': items, 'total': total})


@login_required
def cart_add(request, pid):
    if request.method == 'POST':
        product = get_object_or_404(Product, id=pid)
        qty = int(request.POST.get('quantity', 1))
        item, created = CartItem.objects.get_or_create(
            user=request.user, product=product, defaults={'quantity': qty})
        if not created:                          # 이미 담긴 상품이면 수량만 늘리기
            item.quantity += qty
            item.save()
    return redirect('/shop/cart/')


@login_required
def cart_update(request, item_id):
    if request.method == 'POST':
        item = get_object_or_404(CartItem, id=item_id, user=request.user)
        qty = int(request.POST.get('quantity', 1))
        if qty <= 0:
            item.delete()
        else:
            item.quantity = qty
            item.save()
    return redirect('/shop/cart/')


@login_required
def cart_delete(request, item_id):
    if request.method == 'POST':
        get_object_or_404(CartItem, id=item_id, user=request.user).delete()
    return redirect('/shop/cart/')


@login_required
def order(request):
    if request.method != 'POST':
        return redirect('/shop/cart/')
    items = CartItem.objects.filter(user=request.user).select_related('product')
    if not items:
        return redirect('/shop/cart/')

    new_order = Order.objects.create(user=request.user, total=sum(i.subtotal for i in items))
    for i in items:
        OrderItem.objects.create(
            order=new_order, product=i.product, name=i.product.name,
            price=i.product.final_price, quantity=i.quantity)
    items.delete()                               # 주문한 상품은 장바구니에서 비우기
    return render(request, 'sorder.html', {'order': new_order})
