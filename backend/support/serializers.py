from rest_framework import serializers

from .models import Faq, SupportRequest


class FaqSerializer(serializers.ModelSerializer):
    class Meta:
        model = Faq
        fields = ("id", "question", "answer")


class SupportRequestSerializer(serializers.ModelSerializer):
    reference = serializers.CharField(read_only=True)

    class Meta:
        model = SupportRequest
        fields = ("id", "reference", "topic", "message", "status", "reply", "replied_at", "created_at")


class NewSupportRequestSerializer(serializers.Serializer):
    topic = serializers.ChoiceField(choices=SupportRequest.Topic.choices)
    message = serializers.CharField(min_length=10, max_length=2000, trim_whitespace=True)
