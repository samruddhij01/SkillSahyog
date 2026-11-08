from django.contrib import admin
from .models import Skill, SkillOffer, SkillWant, TradeRequest, Trade, Review

admin.site.register(Skill)
admin.site.register(SkillOffer)
admin.site.register(SkillWant)
admin.site.register(TradeRequest)
admin.site.register(Trade)
admin.site.register(Review)