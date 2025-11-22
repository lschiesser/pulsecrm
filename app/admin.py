from django.contrib import admin
from .models import *
# Register your models here.
admin.site.register(Person)
admin.site.register(Interaktion)
admin.site.register(Branche)
admin.site.register(Unternehmen)

class TagAdmin(admin.ModelAdmin):
    readonly_fields = ('id', )
    list_display = ('id', 'name')
admin.site.register(Tag, TagAdmin)