# from django.shortcuts import render
# from .forms import CotizacionForm
# # Create your views here.
#
# from django.shortcuts import render, get_object_or_404, redirect
# from django.contrib import messages
# from .models import Cotizacion, Vehiculo
# from .forms import CotizacionForm
#
#
# # LISTAR Y BUSCAR
# def cotizacion_list(request):
#   query = request.GET.get('q', '')
#   if query:
#     # Requisito: Búsqueda/filtro funcional
#     cotizaciones = Cotizacion.objects.filter(cliente_nombre__icontains=query)
#   else:
#     cotizaciones = Cotizacion.objects.all()
#   return render(request, 'cotizaciones/cotizacion_list.html', {'cotizaciones': cotizaciones, 'query': query})
#
#
# # CREAR
# def cotizacion_create(request):
#   if request.method == 'POST':
#     form = CotizacionForm(request.POST)
#     if form.is_valid():  # <-- CORRIGE AQUÍ (De 'is_validate' a 'is_valid')
#       form.save()
#       messages.success(request, "Cotización creada con éxito y puesta en estado Pendiente.")
#       return redirect('cotizacion_list')
#   else:
#     form = CotizacionForm()
#   return render(request, 'cotizaciones/cotizacion_form.html', {'form': form, 'titulo': 'Nueva Cotización'})
#
#
# # EDITAR
# def cotizacion_update(request, pk):
#   cotizacion = get_object_or_404(Cotizacion, pk=pk)
#   if cotizacion.estado != 'PENDIENTE':
#     messages.error(request, "No se pueden editar cotizaciones que ya han sido procesadas.")
#     return redirect('cotizacion_list')
#
#   if request.method == 'POST':
#     form = CotizacionForm(request.POST, instance=cotizacion)
#     if form.is_valid():
#       form.save()
#       messages.success(request, "Cotización actualizada correctamente.")
#       return redirect('cotizacion_list')
#   else:
#     form = CotizacionForm(instance=cotizacion)
#   return render(request, 'cotizaciones/cotizacion_form.html', {'form': form, 'titulo': 'Editar Cotización'})
#
#
# # ELIMINAR
# def cotizacion_delete(request, pk):
#   cotizacion = get_object_or_404(Cotizacion, pk=pk)
#   if request.method == 'POST':
#     # Si estaba concretada, liberamos el vehículo antes de borrar
#     if cotizacion.estado == 'VENTA_CONCRETADA':
#       vehiculo = cotizacion.vehiculo
#       vehiculo.estado = 'DISPONIBLE'
#       vehiculo.save()
#     # Eliminar siempre la cotización
#     cotizacion.delete()
#     messages.success(request, "Cotización eliminada con éxito.")
#     return redirect('cotizacion_list')
#   return redirect('cotizacion_list')
#
#
# # FLUJO: AUTORIZAR VENTA (Gerente Comercial)
# def autorizar_venta(request, pk):
#   cotizacion = get_object_or_404(Cotizacion, pk=pk)
#   if cotizacion.estado == 'PENDIENTE':
#     vehiculo = cotizacion.vehiculo
#     if vehiculo.estado == 'DISPONIBLE':
#       # Transición de estados del negocio
#       cotizacion.estado = 'VENTA_CONCRETADA'
#       cotizacion.save()
#
#       vehiculo.estado = 'VENDIDO'
#       vehiculo.save()
#       messages.success(request, f"¡Venta Concretada! El vehículo {vehiculo} ha sido marcado como Vendido.")
#     else:
#       messages.error(request, "El vehículo ya no está disponible.")
#   else:
#     messages.error(request, "Esta cotización ya fue procesada previamente.")
#   return redirect('cotizacion_list')
#
#
# # FLUJO: RECHAZAR VENTA
# def rechazar_venta(request, pk):
#   cotizacion = get_object_or_404(Cotizacion, pk=pk)
#   if cotizacion.estado == 'PENDIENTE':
#     cotizacion.estado = 'RECHAZADA'
#     cotizacion.save()
#     messages.warning(request, "La cotización ha sido rechazada.")
#   return redirect('cotizacion_list')

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.forms import modelform_factory, Select, TextInput, NumberInput
from django.db import models
from .models import Cotizacion, Vehiculo

CotizacionFormBase = modelform_factory(
    Cotizacion,
    fields=['vehiculo', 'cliente_nombre', 'vendedor_nombre', 'precio_negociado'],
    widgets={
        'vehiculo': Select(attrs={'class': 'form-select'}),
        'cliente_nombre': TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre del Cliente'}),
        'vendedor_nombre': TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre del Vendedor'}),
        'precio_negociado': NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
    }
)

# Validación personalizada
def clean(self):
    cleaned_data = super(CotizacionFormBase, self).clean()
    vehiculo = cleaned_data.get('vehiculo')
    precio_negociado = cleaned_data.get('precio_negociado')
    if vehiculo and precio_negociado:
        limite_descuento = float(vehiculo.precio_lista) * 0.70
        if float(precio_negociado) < limite_descuento:
            self.add_error(
                'precio_negociado',
                f"El precio negociado es demasiado bajo. Mínimo permitido: ${limite_descuento:.2f}"
            )
    return cleaned_data
CotizacionFormBase.clean = clean

# LISTAR Y BUSCAR
def cotizacion_list(request):
    query = request.GET.get('q', '')
    if query:
        cotizaciones = Cotizacion.objects.filter(cliente_nombre__icontains=query).order_by('-fecha_creacion')
    else:
        cotizaciones = Cotizacion.objects.all().order_by('-fecha_creacion')
    return render(request, 'cotizaciones/cotizacion_list.html', {'cotizaciones': cotizaciones, 'query': query})


# CREAR
def cotizacion_create(request):
    if request.method == 'POST':
        form = CotizacionFormBase(request.POST)
        if form.is_valid():
            cotizacion = form.save(commit=False)
            cotizacion.estado = 'PENDIENTE'
            cotizacion.save()
            messages.success(request, "Cotización creada con éxito y puesta en estado Pendiente.")
            return redirect('cotizacion_list')
    else:
        form = CotizacionFormBase()
        form.fields['vehiculo'].queryset = Vehiculo.objects.filter(estado='DISPONIBLE')
    return render(request, 'cotizaciones/cotizacion_form.html', {'form': form, 'titulo': 'Nueva Cotización'})


# EDITAR
def cotizacion_update(request, pk):
    cotizacion = get_object_or_404(Cotizacion, pk=pk)
    if cotizacion.estado != 'PENDIENTE':
        messages.error(request, "No se pueden editar cotizaciones que ya han sido procesadas.")
        return redirect('cotizacion_list')

    if request.method == 'POST':
        form = CotizacionFormBase(request.POST, instance=cotizacion)
        if form.is_valid():
            form.save()
            messages.success(request, "Cotización actualizada correctamente.")
            return redirect('cotizacion_list')
    else:
        form = CotizacionFormBase(instance=cotizacion)
        form.fields['vehiculo'].queryset = Vehiculo.objects.filter(
            models.Q(estado='DISPONIBLE') | models.Q(pk=cotizacion.vehiculo.pk))
    return render(request, 'cotizaciones/cotizacion_form.html', {'form': form, 'titulo': 'Editar Cotización'})


# ELIMINAR
def cotizacion_delete(request, pk):
    cotizacion = get_object_or_404(Cotizacion, pk=pk)
    if request.method == 'POST':
        if cotizacion.estado == 'VENTA_CONCRETADA':
            vehiculo = cotizacion.vehiculo
            vehiculo.estado = 'DISPONIBLE'
            vehiculo.save()
        cotizacion.delete()
        messages.success(request, "Cotización eliminada con éxito.")
    return redirect('cotizacion_list')


# AUTORIZAR VENTA
def autorizar_venta(request, pk):
    cotizacion = get_object_or_404(Cotizacion, pk=pk)
    if cotizacion.estado == 'PENDIENTE':
        vehiculo = cotizacion.vehiculo
        if vehiculo.estado == 'DISPONIBLE':
            cotizacion.estado = 'VENTA_CONCRETADA'
            cotizacion.save()
            vehiculo.estado = 'VENDIDO'
            vehiculo.save()
            messages.success(request, f"¡Venta Concretada! El vehículo {vehiculo} ha sido marcado como Vendido.")
        else:
            messages.error(request, "El vehículo ya no está disponible.")
    else:
        messages.error(request, "Esta cotización ya fue procesada previamente.")
    return redirect('cotizacion_list')


# RECHAZAR VENTA
def rechazar_venta(request, pk):
    cotizacion = get_object_or_404(Cotizacion, pk=pk)
    if cotizacion.estado == 'PENDIENTE':
        cotizacion.estado = 'RECHAZADA'
        cotizacion.save()
        messages.warning(request, "La cotización ha sido rechazada.")
    return redirect('cotizacion_list')
