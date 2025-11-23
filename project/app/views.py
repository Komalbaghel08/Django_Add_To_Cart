from decimal import Decimal
from django.shortcuts import render, get_object_or_404, redirect
from .models import Product,Product1
from django.views.decorators.csrf import csrf_exempt

# Create your views here.
CART_SESSION_ID = 'cart'

def _get_cart(session):
    return session.setdefault(CART_SESSION_ID, {})

def product_list(request):
    products = Product.objects.all()
    return render(request, 'product_list.html', {'products': products})

def cart_add(request, product_id):
    if request.method != 'POST':
        return redirect('app:product_list')
   
    product = get_object_or_404(Product, pk=product_id)
    cart = _get_cart(request.session)
    pid = str(product_id)
    
    try:
        qty = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        qty = 1

    if qty <= 0:
        return redirect('app:product_list')

    cart[pid] = cart.get(pid, 0) + qty
    request.session.modified = True
    return redirect('app:cart_detail')

def cart_remove(request, product_id):
    cart = _get_cart(request.session)
    pid = str(product_id)
    if pid in cart:
        del cart[pid]
        request.session.modified = True
    return redirect('app:cart_detail')

def cart_update(request, product_id):
    if request.method != 'POST':
        return redirect('app:cart_detail')

    cart = _get_cart(request.session)
    pid = str(product_id)

    try:
        qty = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        qty = 1

    if qty <= 0:
        if pid in cart:
            del cart[pid]
    else:
        cart[pid] = qty

    request.session.modified = True
    return redirect('app:cart_detail')

def cart_detail(request):
    cart = _get_cart(request.session)
    product_ids = [int(pid) for pid in cart.keys()] if cart else []
    products = Product.objects.filter(id__in=product_ids) if product_ids else Product.objects.none()

    cart_items = []
    total = Decimal('0.00')
    for p in products:
        pid = str(p.id)
        quantity = cart.get(pid, 0)
        line_total = p.price * quantity
        total += line_total
        cart_items.append({
            'product': p,
            'quantity': quantity,
            'line_total': line_total,
        })
    return render(request, 'cart_detail.html', {'cart_items': cart_items, 'total': total})

import razorpay

def payment(request):
    global payment
    if request.method=="POST":
        # amount in paisa
        # amount = request.POST.get('amount')
        # print(amount,type(amount))
        amount = float(request.POST.get('amount')) * 100
        
        client = razorpay.Client(auth =("rzp_test_pr99iascS1WRtU" , "UTDIzPGwICnAssu3Q3lk7zUi"))
        # create order
        
        data = { "amount": amount, "currency": "INR", "receipt": "order_rcptid_11" }
        payment = client.order.create(data=data)
        print(payment)
        product = Product1.objects.create( amount =amount , order_id = payment['id'])
    cart = _get_cart(request.session)
    product_ids = [int(pid) for pid in cart.keys()] if cart else []
    products = Product.objects.filter(id__in=product_ids) if product_ids else Product.objects.none()

    cart_items = []
    total = Decimal('0.00')
    for p in products:
        pid = str(p.id)
        quantity = cart.get(pid, 0)
        line_total = p.price * quantity
        total += line_total
        cart_items.append({
            'product': p,
            'quantity': quantity,
            'line_total': line_total,
        })
    return render(request, 'cart_detail.html', {'cart_items': cart_items, 'total': total,'payment':payment})
    
@csrf_exempt
def payment_status(request):
       if request.method=="POST": 
        response = request.POST
        # print(response) 
        # print(payment)

        razorpay_data = {
            'razorpay_order_id': response['razorpay_order_id'],
            'razorpay_payment_id': response['razorpay_payment_id'],
            'razorpay_signature': response['razorpay_signature']
        }

        # client instance
        client = razorpay.Client(auth =("rzp_test_pr99iascS1WRtU" , "UTDIzPGwICnAssu3Q3lk7zUi"))

        try:
            status = client.utility.verify_payment_signature(razorpay_data)
            product = Product.objects.get(order_id=response['razorpay_order_id'])
            product.razorpay_payment_id = response ['razorpay_payment_id']
            product.paid = True
            product.save()
            
            return render(request, 'app/success.html', {'status': True})
        except:
            return render(request, 'app/success.html', {'status': False})
    