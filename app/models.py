from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from django.db.models import Q, F


class Skill(models.Model):
    name = models.CharField(max_length=120, unique=True)

    def __str__ (self):
        return self.name


class SkillOffer(models.Model):
    user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='offers')
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name='offered_by')
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'skill'], name='unique_offer_per_user_skill'),
        ]

    def __str__(self):
        return f"{self.user.username} offers {self.skill.name}"


class SkillWant(models.Model):
    user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='wants')
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name='wanted_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'skill'], name='unique_want_per_user_skill'),
        ]

    def __str__(self):
        return f"{self.user.username} wants {self.skill.name}"

class TradeRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
        ('cancelled', 'Cancelled'),
    ]

    from_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='sent_request')
    to_user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='receive_request')
    offer_skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name='+')
    want_skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name='+')
    message = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__ (self):
        return f"{self.from_user.username} -> {self.to_user.username} ({self.status})"


class Trade(models.Model):
    STATUS_CHOICES = [
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('disputed', 'Disputed'),
    ]

    participants = models.ManyToManyField('auth.User', related_name='trades')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='in_progress')
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    def __str__ (self):
        return f"Trade #{self.pk} ({self.status})"


class Review(models.Model):
    trade = models.ForeignKey(Trade, on_delete=models.CASCADE, related_name='reviews')
    reviewer = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='reviews_written')
    reviewee = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='reviews_received')
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['trade', 'reviewer', 'reviewee'],
                name='unique_review_per_pair',
            ),
            models.CheckConstraint(
                condition=~Q(reviewer=F('reviewee')),
                name='no_self_review',
            ),
        ]

    def clean(self):
        if self.trade.status != 'completed':
            raise ValidationError("You can only review a completed trade.")
        members = self.trade.participants.all()
        if self.reviewer not in members or self.reviewee not in members:
            raise ValidationError("Both users must be participants in this trade.")

    def __str__ (self):
        return f"{self.reviewer.username} -> {self.reviewee.username}: {self.rating}/5"

    
class Message(models.Model):
    trade = models.ForeignKey('Trade', on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='sent_messages')
    text = models.CharField(max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"{self.sender.username}: {self.text[:30]}"

    
class Notification(models.Model):
    user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='notifications')
    message = models.CharField(max_length=255)
    link = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"To {self.user.username}: {self.message}" 
    
class CircleTradeProposal(models.Model):
    cycle_key = models.CharField(max_length=255)
    initiator = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='circle_proposals_started')
    participants = models.ManyToManyField('auth.User', related_name='circle_proposals')
    accepted_by = models.ManyToManyField('auth.User', related_name='circle_proposals_accepted', blank=True)
    status = models.CharField(
        max_length=20,
        choices=[('pending', 'Pending'), ('completed', 'Completed')],
        default='pending',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Circle ({self.cycle_key}) — {self.status}"