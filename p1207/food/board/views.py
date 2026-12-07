from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from .models import Review, MemberRecipe
from .forms import ReviewForm, MemberRecipeForm

POPULAR_MIN_LIKES = 3     # 좋아요가 이 숫자 이상이면 메인페이지 인기 회원 레시피에 노출


def post_list(request):
    tab = request.GET.get('tab', 'review')        # review: 사용후기 / recipe: 회원 레시피
    sort = request.GET.get('sort', 'latest')      # latest: 최신순 / popular: 인기순
    dish = request.GET.get('dish', '')            # 특정 요리의 후기만 보기

    if tab == 'recipe':
        posts = MemberRecipe.objects.annotate(like_n=Count('likes'))
        if sort == 'popular':
            posts = posts.order_by('-like_n', '-created_at')
        else:
            posts = posts.order_by('-created_at')
    else:
        posts = Review.objects.order_by('-created_at')
        if dish:
            posts = posts.filter(dish_title=dish)

    return render(request, 'blist.html', {
        'tab': tab,
        'sort': sort,
        'dish': dish,
        'posts': posts,
        'popular_min': POPULAR_MIN_LIKES,
    })


@login_required
def review_create(request):
    if request.method == 'POST':
        form = ReviewForm(request.POST, request.FILES)
        if form.is_valid():
            review = form.save(commit=False)
            review.user = request.user
            review.save()
            return redirect('/board/blist/')
    else:
        # 요리 상세 화면에서 ?dish=요리이름 으로 넘어오면 미리 채워 두기
        form = ReviewForm(initial={'dish_title': request.GET.get('dish', '')})
    return render(request, 'breview_form.html', {'form': form})


@login_required
def recipe_create(request):
    if request.method == 'POST':
        form = MemberRecipeForm(request.POST, request.FILES)
        if form.is_valid():
            recipe = form.save(commit=False)
            recipe.user = request.user
            recipe.save()
            return redirect(f'/board/recipe/{recipe.id}/')
    else:
        form = MemberRecipeForm()
    return render(request, 'brecipe_form.html', {'form': form})


def recipe_detail(request, pk):
    recipe = get_object_or_404(MemberRecipe, id=pk)
    liked = request.user.is_authenticated and recipe.likes.filter(id=request.user.id).exists()
    return render(request, 'brecipe_detail.html', {
        'recipe': recipe,
        'liked': liked,
        'like_n': recipe.likes.count(),
        'popular_min': POPULAR_MIN_LIKES,
    })


@login_required
def recipe_like(request, pk):
    if request.method == 'POST':
        recipe = get_object_or_404(MemberRecipe, id=pk)
        if recipe.likes.filter(id=request.user.id).exists():
            recipe.likes.remove(request.user)      # 이미 눌렀으면 취소
        else:
            recipe.likes.add(request.user)
    return redirect(f'/board/recipe/{pk}/')
