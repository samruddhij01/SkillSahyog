from django.urls import reverse
from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import SkillOffer, SkillWant, TradeRequest, Skill, Trade, Review, Notification, Message, CircleTradeProposal
from .forms import SkillOfferForm, SkillWantForm, TradeRequestForm, SkillForm, ReviewForm, MessageForm
from django.contrib.auth.models import User
from django.utils import timezone
import requests
from .notifications import notify

def signup_view(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("app:home")
    else:
        form = UserCreationForm()

    return render(request, "app/signup.html", {"form": form})


def home_view(request):
    return render(request, "app/home.html")


def skill_list_view(request):
    skills = Skill.objects.all()
    return render(request, "app/skill_list.html", {"skills": skills})


@login_required
def my_offers_view(request):
    if request.method == "POST":
        form = SkillOfferForm(request.POST)
        if form.is_valid():
            already_offered = SkillOffer.objects.filter(
                user=request.user, skill=form.cleaned_data["skill"]
            ).exists()
            if already_offered:
                form.add_error("skill", "You already offer this skill.")
            else:
                offer = form.save(commit=False)
                offer.user = request.user
                offer.save()
                return redirect("app:my_offers")
    else:
        form = SkillOfferForm()

    offers = SkillOffer.objects.filter(user=request.user)
    return render(request, "app/my_offers.html", {"form": form, "offers": offers})

@login_required
def delete_offer_view(request, offer_id):
    if request.method != "POST":
        return redirect("app:my_offers")

    offer = get_object_or_404(SkillOffer, id=offer_id, user=request.user)
    skill_name = offer.skill.name
    offer.delete()
    messages.success(request, f"Removed your offer: {skill_name}.")
    return redirect("app:my_offers")

@login_required
def my_wants_view(request):
    if request.method == "POST":
        form = SkillWantForm(request.POST)
        if form.is_valid():
            already_wanted = SkillWant.objects.filter(
                user=request.user, skill=form.cleaned_data["skill"]
            ).exists()
            if already_wanted:
                form.add_error("skill", "You already want this skill.")
            else:
                want = form.save(commit=False)
                want.user = request.user
                want.save()
                return redirect("app:my_wants")
    else:
        form = SkillWantForm()

    wants = SkillWant.objects.filter(user=request.user)
    return render(request, "app/my_wants.html", {"form": form, "wants": wants})


@login_required
def send_trade_request_view(request):
    if request.method == "POST":
        form = TradeRequestForm(request.POST)
        if form.is_valid():
            to_user = form.cleaned_data["to_user"]
            pair = frozenset([request.user.username, to_user.username])

            already_traded = any(
                frozenset(t.participants.values_list("username", flat=True)) == pair
                for t in request.user.trades.filter(status__in=["in_progress", "completed"])
            )
            already_pending = TradeRequest.objects.filter(
                from_user=request.user, to_user=to_user, status="pending"
            ).exists()

            if already_traded:
                form.add_error(None, "You already have a trade with this person.")
            elif already_pending:
                form.add_error(None, "You already have a pending request to this person.")
            else:
                trade_request = form.save(commit=False)
                trade_request.from_user = request.user
                trade_request.save()
                notify(trade_request.to_user, f"{request.user.username} sent you a trade request.", link=reverse('app:my_trade_requests'))
                return redirect("app:my_trade_requests")
    else:
        initial = {}
        if request.GET.get("to"):
            initial["to_user"] = request.GET.get("to")
        if request.GET.get("offer"):
            initial["offer_skill"] = request.GET.get("offer")
        if request.GET.get("want"):
            initial["want_skill"] = request.GET.get("want")
        form = TradeRequestForm(initial=initial)

    return render(request, "app/send_trade_request.html", {"form": form})


@login_required
def my_trade_requests_view(request):
    sent = TradeRequest.objects.filter(from_user=request.user)
    received = TradeRequest.objects.filter(to_user=request.user)
    return render(request, "app/my_trade_requests.html", {"sent": sent, "received": received})


@login_required
def accept_trade_request_view(request, request_id):
    trade_request = get_object_or_404(
        TradeRequest, id=request_id, to_user=request.user, status="pending"
    )
    trade_request.status = "accepted"
    trade_request.save()

    trade = Trade.objects.create()
    trade.participants.add(trade_request.from_user, trade_request.to_user)

    notify(trade_request.from_user, f"{request.user.username} accepted your trade request.", link=reverse('app:my_trades'))

    return redirect("app:my_trade_requests")


@login_required
def reject_trade_request_view(request, request_id):
    trade_request = get_object_or_404(TradeRequest, id=request_id, to_user=request.user)
    trade_request.status = "rejected"
    trade_request.save()
    return redirect("app:my_trade_requests")


@login_required
def cancel_trade_request_view(request, request_id):
    trade_request = get_object_or_404(TradeRequest, id=request_id, from_user=request.user)
    trade_request.status = "cancelled"
    trade_request.save()
    return redirect("app:my_trade_requests")


@login_required
def find_matches_view(request):
    my_offered_skill_ids = set(
        SkillOffer.objects.filter(user=request.user).values_list("skill_id", flat=True)
    )
    my_wanted_skill_ids = set(
        SkillWant.objects.filter(user=request.user).values_list("skill_id", flat=True)
    )

    matches = []

    # Trades that already exist: {set of usernames: trade status}
    existing_trades = {}
    for t in request.user.trades.filter(status__in=["in_progress", "completed"]).order_by("created_at"):
        names = frozenset(t.participants.values_list("username", flat=True))
        existing_trades[names] = t.status

    candidate_offers = SkillOffer.objects.filter(skill_id__in=my_wanted_skill_ids).exclude(user=request.user)

    for offer in candidate_offers:
        other_user = offer.user
        other_user_wanted_skill_ids = set(
            SkillWant.objects.filter(user=other_user).values_list("skill_id", flat=True)
        )

        shared = other_user_wanted_skill_ids & my_offered_skill_ids
        if shared:
            matches.append({
                "other_user": other_user,
                "they_offer": offer.skill,
                "they_want": Skill.objects.filter(id__in=shared),
                "trade_status": existing_trades.get(frozenset([request.user.username, other_user.username])),
            })

    return render(request, "app/matches.html", {"matches": matches})


@login_required
def find_circles_view(request):
    all_users = User.objects.all()

    offers_by_user = {}
    wants_by_user = {}

    for user in all_users:
        offers_by_user[user.username] = set(
            SkillOffer.objects.filter(user=user).values_list("skill_id", flat=True)
        )
        wants_by_user[user.username] = set(
            SkillWant.objects.filter(user=user).values_list("skill_id", flat=True)
        )

    graph = {}

    for user in all_users:
        graph[user.username] = []

        for other_user in all_users:
            if other_user == user:
                continue

            if offers_by_user[user.username] & wants_by_user[other_user.username]:
                graph[user.username].append(other_user.username)

    try:
        response = requests.post(
        f"{settings.FLASK_URL}/find-cycles",
            json={"graph": graph},
            timeout=25,
        )
        response.raise_for_status()
        raw_cycles = response.json().get("cycles", [])
    except ValueError:
        messages.error(request, "The circle matcher sent an unexpected answer. Please try again in a minute.")
        return render(request, "app/circles.html", {"cycles": []})
    except requests.RequestException:
        tries = request.GET.get("try", "0")
        attempt = int(tries) + 1 if tries.isdigit() else 1
        if attempt <= 4:
            messages.info(request, "The circle matcher is waking up. Free servers sleep when idle, so this can take a minute.")
            return render(request, "app/circles.html", {"cycles": [], "waking": True, "next_try": attempt})
        messages.error(request, "The circle matcher is not responding right now. Please try again in a minute.")
        return render(request, "app/circles.html", {"cycles": []})
    raw_cycles = [c for c in raw_cycles if request.user.username in c]
    skill_lookup = {skill.id: skill.name for skill in Skill.objects.all()}

    # Circles that already became a trade: {set of usernames: trade status}
    existing_trades = {}
    for t in request.user.trades.filter(status__in=["in_progress", "completed"]).order_by("created_at"):
        names = frozenset(t.participants.values_list("username", flat=True))
        existing_trades[names] = t.status

    cycles = []
    for cycle in raw_cycles:
        steps = []
        length = len(cycle)
        for i in range(length):
            giver = cycle[i]
            receiver = cycle[(i + 1) % length]
            shared_skill_ids = offers_by_user[giver] & wants_by_user[receiver]
            skill_names = [skill_lookup[sid] for sid in shared_skill_ids if sid in skill_lookup]
            steps.append({
                "username": giver,
                "gives_skill": ", ".join(skill_names) if skill_names else "a skill",
            })
        cycles.append({
            "steps": steps,
            "usernames_csv": ",".join(cycle),
            "start_username": cycle[0],
            "trade_status": existing_trades.get(frozenset(cycle)),
        })

    return render(request, "app/circles.html", {"cycles": cycles})


@login_required
def my_trades_view(request):
    trades = request.user.trades.all().order_by("-created_at")
    return render(request, "app/my_trades.html", {"trades": trades})


@login_required
def complete_trade_view(request, trade_id):
    trade = get_object_or_404(Trade, id=trade_id, participants=request.user)
    trade.status = "completed"
    trade.completed_at = timezone.now()
    trade.save()

    for participant in trade.participants.exclude(id=request.user.id):
        notify(participant, f"{request.user.username} marked Trade #{trade.id} as completed.", link=reverse('app:my_trades'))

    return redirect("app:my_trades")


@login_required
def add_skill_view(request):
    if request.method == "POST":
        form = SkillForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("app:skill_list")
    else:
        form = SkillForm()

    return render(request, "app/add_skill.html", {"form": form})


@login_required
def leave_review_view(request, trade_id):
    trade = get_object_or_404(Trade, id=trade_id, participants=request.user, status="completed")
    reviewee = trade.participants.exclude(id=request.user.id).first()

    already_reviewed = Review.objects.filter(
        trade=trade, reviewer=request.user, reviewee=reviewee
    ).exists()
    if already_reviewed:
        messages.info(request, "You have already reviewed this trade.")
        return redirect("app:my_trades")

    if request.method == "POST":
        form = ReviewForm(request.POST)
        form.instance.trade = trade
        form.instance.reviewer = request.user
        form.instance.reviewee = reviewee
        if form.is_valid():
            form.save()
            notify(reviewee, f"{request.user.username} left you a review on Trade #{trade.id}.", link=reverse('app:my_reviews'))
            return redirect("app:my_trades")
    else:
        form = ReviewForm()

    return render(request, "app/leave_review.html", {"form": form, "trade": trade, "reviewee": reviewee})


@login_required
def my_reviews_view(request):
    reviews = request.user.reviews_received.all().order_by("-created_at")
    return render(request, "app/my_reviews.html", {"reviews": reviews})


@login_required
def notifications_view(request):
    notifications = list(request.user.notifications.order_by('-created_at'))
    request.user.notifications.filter(is_read=False).update(is_read=True)
    return render(request, 'app/notifications.html', {'notifications': notifications})


@login_required
def trade_messages_view(request, trade_id):
    trade = get_object_or_404(Trade, id=trade_id)

    if request.user not in trade.participants.all():
        return redirect('app:my_trades')

    if request.method == "POST":
        form = MessageForm(request.POST)
        if form.is_valid():
            new_message = form.save(commit=False)
            new_message.trade = trade
            new_message.sender = request.user
            new_message.save()
            for participant in trade.participants.exclude(id=request.user.id):
                notify(participant, f"{request.user.username} sent you a message on Trade #{trade.id}.", link=reverse('app:trade_messages', args=[trade.id]))
            return redirect('app:trade_messages', trade_id=trade.id)
    else:
        form = MessageForm()

    thread = trade.messages.all()
    return render(request, 'app/trade_messages.html', {
        'trade': trade,
        'thread': thread,
        'form': form,
    })


@login_required
def start_or_accept_circle_view(request):
    if request.method != "POST":
        return redirect("app:find_circles")

    cycle_value = request.POST.get("cycle", "")
    usernames = [name for name in cycle_value.split(",") if name]

    if request.user.username not in usernames:
        return redirect("app:find_circles")

    proposal = CircleTradeProposal.objects.filter(
        cycle_key=cycle_value, status="pending"
    ).first()

    if proposal is None:
        proposal = CircleTradeProposal.objects.create(
            cycle_key=cycle_value,
            initiator=request.user,
        )
        users = User.objects.filter(username__in=usernames)
        proposal.participants.set(users)

        for username in usernames:
            if username != request.user.username:
                other_user = User.objects.filter(username=username).first()
                if other_user:
                    notify(
                        other_user,
                        f"{request.user.username} wants to start a circle trade with you.",
                        link=reverse("app:circle_proposals"),
                    )

    proposal.accepted_by.add(request.user)

    if proposal.accepted_by.count() == proposal.participants.count():
        trade = Trade.objects.create()
        trade.participants.set(proposal.participants.all())
        proposal.status = "completed"
        proposal.save()

        for participant in proposal.participants.exclude(id=request.user.id):
            notify(
                participant,
                "Everyone accepted! Your circle trade has started.",
                link=reverse("app:my_trades"),
            )

    return redirect("app:circle_proposals")


@login_required
def circle_proposals_view(request):
    proposals = CircleTradeProposal.objects.filter(
        participants=request.user, status="pending"
    ).order_by("-created_at")
    return render(request, "app/circle_proposals.html", {"proposals": proposals})

@login_required
def delete_want_view(request, want_id):
    if request.method != "POST":
        return redirect("app:my_wants")

    want = get_object_or_404(SkillWant, id=want_id, user=request.user)
    skill_name = want.skill.name
    want.delete()
    messages.success(request, f"Removed your want: {skill_name}.")
    return redirect("app:my_wants")

