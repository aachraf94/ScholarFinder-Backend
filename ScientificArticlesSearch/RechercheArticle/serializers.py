from rest_framework import serializers
from Articles.models import Article, Auteur, Institution, MotCle
from .models import SearchAnalytics, PopularSearch


class InstitutionSearchResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = Institution
        fields = ["id", "nom"]
        ref_name = 'InstitutionSearchResultSerializer'


class AuteurSearchResultSerializer(serializers.ModelSerializer):
    institutions = InstitutionSearchResultSerializer(many=True, read_only=True)
    
    class Meta:
        model = Auteur
        fields = ["id", "nom", "institutions"]
        ref_name = 'AuteurSearchResultSerializer'


class MotCleSearchResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = MotCle
        fields = ["id", "text"]
        ref_name = 'MotCleSearchResultSerializer'


class ArticleSearchResultSerializer(serializers.ModelSerializer):
    auteurs = AuteurSearchResultSerializer(many=True, read_only=True)
    mot_cles = MotCleSearchResultSerializer(many=True, read_only=True)
    publication_year = serializers.SerializerMethodField()
    excerpt = serializers.SerializerMethodField()
    
    class Meta:
        model = Article
        fields = [
            "id", "titre", "resume", "auteurs", "mot_cles", 
            "date_de_publication", "publication_year", "url", 
            "is_validated", "excerpt"
        ]
        ref_name = 'ArticleSearchResultSerializer'
    
    def get_publication_year(self, obj):
        """Extract year from publication date"""
        if obj.date_de_publication:
            return obj.date_de_publication.year
        return None
    
    def get_excerpt(self, obj):
        """Get first 200 characters of full text as excerpt"""
        if obj.text_integral:
            return obj.text_integral[:200] + "..." if len(obj.text_integral) > 200 else obj.text_integral
        return obj.resume[:200] + "..." if len(obj.resume) > 200 else obj.resume


class SearchAnalyticsSerializer(serializers.ModelSerializer):
    user_username = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = SearchAnalytics
        fields = ['id', 'user_username', 'query', 'filters', 'results_count', 'search_date']
        read_only_fields = ['id', 'search_date']


class PopularSearchSerializer(serializers.ModelSerializer):
    class Meta:
        model = PopularSearch
        fields = ['query', 'search_count', 'last_searched']
        read_only_fields = ['search_count', 'last_searched']