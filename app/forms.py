from django import forms
from django.contrib.auth.models import User
from .models import SkillOffer, SkillWant, TradeRequest, Skill, Review,Message

class SkillOfferForm(forms.ModelForm):
    class Meta:
        model = SkillOffer
        fields = ["skill", "description"]


class SkillWantForm(forms.ModelForm):
    class Meta:
        model = SkillWant
        fields = ["skill"]
        
class TradeRequestForm(forms.ModelForm):
    class Meta:
        model = TradeRequest
        fields = ["to_user", "offer_skill", "want_skill", "message"]
        
class SkillForm(forms.ModelForm):
    class Meta:
        model = Skill
        fields = ["name"]

class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ["rating", "comment"]

class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ['text']
        widgets = {
            'text': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Type a message...',
            }),
        }