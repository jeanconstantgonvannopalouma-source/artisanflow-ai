"""
ArtisanFlow AI - Générateur XML Factur-X (Norme EN 16931 / UN/CEFACT CII)
Conforme aux exigences de la réforme fiscale de la facturation électronique 2027.
Profil : Factur-X BASIC / EN 16931
"""
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Dict, Any, List


def generate_facturx_xml(invoice_data: Dict[str, Any], company_data: Dict[str, Any], client_data: Dict[str, Any]) -> bytes:
    """
    Génère le document XML Factur-X au format UN/CEFACT CrossIndustryInvoice.
    """
    # Namespaces Factur-X / CII
    rsm = "urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100"
    ram = "urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100"
    udt = "urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100"
    qdt = "urn:un:unece:uncefact:data:standard:QualifiedDataType:100"

    ET.register_namespace("rsm", rsm)
    ET.register_namespace("ram", ram)
    ET.register_namespace("udt", udt)
    ET.register_namespace("qdt", qdt)

    root = ET.Element(f"{{{rsm}}}CrossIndustryInvoice")

    # 1. ExchangedDocumentContext
    context = ET.SubElement(root, f"{{{rsm}}}ExchangedDocumentContext")
    guideline = ET.SubElement(context, f"{{{ram}}}GuidelineSpecifiedDocumentContextParameter")
    guideline_id = ET.SubElement(guideline, f"{{{ram}}}ID")
    guideline_id.text = "urn:cen.eu:en16931:2017#compliant#urn:factur-x.eu:1p0:basic"

    # 2. ExchangedDocument (En-tête de facture)
    doc = ET.SubElement(root, f"{{{rsm}}}ExchangedDocument")
    doc_id = ET.SubElement(doc, f"{{{ram}}}ID")
    doc_id.text = str(invoice_data.get("invoice_number") or "FAC-2027-001")

    # TypeCode : 380 = Facture commerciale, 386 = Facture d'acompte
    type_code = ET.SubElement(doc, f"{{{ram}}}TypeCode")
    is_deposit = "AC30" in str(invoice_data.get("invoice_number", ""))
    type_code.text = "386" if is_deposit else "380"

    issue_date_elem = ET.SubElement(doc, f"{{{ram}}}IssueDateTime")
    udt_date = ET.SubElement(issue_date_elem, f"{{{udt}}}DateTimeString", format="102")
    raw_date = str(invoice_data.get("issue_date") or invoice_data.get("created_at") or datetime.now().strftime("%Y-%m-%d"))
    clean_date = raw_date.replace("-", "")[:8]
    udt_date.text = clean_date if len(clean_date) == 8 else datetime.now().strftime("%Y%m%d")

    # 3. SupplyChainTradeTransaction
    transaction = ET.SubElement(root, f"{{{rsm}}}SupplyChainTradeTransaction")

    # 3.1 Émetteur (Vendeur / Artisan)
    trade_agreement = ET.SubElement(transaction, f"{{{ram}}}ApplicableHeaderTradeAgreement")
    seller = ET.SubElement(trade_agreement, f"{{{ram}}}SellerTradeParty")

    seller_name = ET.SubElement(seller, f"{{{ram}}}Name")
    seller_name.text = company_data.get("company_name") or "Artisan BTP"

    seller_siret = (company_data.get("siret") or "99999999900010").replace(" ", "").replace(".", "")
    seller_legal = ET.SubElement(seller, f"{{{ram}}}SpecifiedLegalOrganization")
    legal_id = ET.SubElement(seller_legal, f"{{{ram}}}ID", schemeID="0002")  # 0002 = SIRET
    legal_id.text = seller_siret

    seller_addr = ET.SubElement(seller, f"{{{ram}}}PostalTradeAddress")
    seller_line = ET.SubElement(seller_addr, f"{{{ram}}}LineOne")
    seller_line.text = company_data.get("address") or "France"
    seller_country = ET.SubElement(seller_addr, f"{{{ram}}}CountryID")
    seller_country.text = "FR"

    if company_data.get("vat_number"):
        tax_reg = ET.SubElement(seller, f"{{{ram}}}SpecifiedTaxRegistration")
        vat_id = ET.SubElement(tax_reg, f"{{{ram}}}ID", schemeID="VA")
        vat_id.text = company_data.get("vat_number")

    # 3.2 Destinataire (Client)
    buyer = ET.SubElement(trade_agreement, f"{{{ram}}}BuyerTradeParty")
    buyer_name = ET.SubElement(buyer, f"{{{ram}}}Name")
    buyer_name.text = client_data.get("name") or invoice_data.get("client_name") or "Client Particulier"

    buyer_addr = ET.SubElement(buyer, f"{{{ram}}}PostalTradeAddress")
    buyer_line = ET.SubElement(buyer_addr, f"{{{ram}}}LineOne")
    buyer_line.text = client_data.get("address") or invoice_data.get("client_address") or "France"
    buyer_country = ET.SubElement(buyer_addr, f"{{{ram}}}CountryID")
    buyer_country.text = "FR"

    # 3.3 Livraison
    delivery = ET.SubElement(transaction, f"{{{ram}}}ApplicableHeaderTradeDelivery")

    # 3.4 Règlement et Totaux financiers
    settlement = ET.SubElement(transaction, f"{{{ram}}}ApplicableHeaderTradeSettlement")
    currency = ET.SubElement(settlement, f"{{{ram}}}InvoiceCurrencyCode")
    currency.text = "EUR"

    tot_ht = float(invoice_data.get("total_ht") or 0.0)
    tot_tva = float(invoice_data.get("total_tva") or 0.0)
    tot_ttc = float(invoice_data.get("total_ttc") or (tot_ht + tot_tva))
    vat_rate = float(invoice_data.get("vat_rate") or 10.0)

    # Ventilation TVA
    tax_elem = ET.SubElement(settlement, f"{{{ram}}}ApplicableTradeTax")
    tax_calc = ET.SubElement(tax_elem, f"{{{ram}}}CalculatedAmount")
    tax_calc.text = f"{tot_tva:.2f}"
    tax_type = ET.SubElement(tax_elem, f"{{{ram}}}TypeCode")
    tax_type.text = "VAT"
    tax_basis = ET.SubElement(tax_elem, f"{{{ram}}}BasisAmount")
    tax_basis.text = f"{tot_ht:.2f}"
    category = ET.SubElement(tax_elem, f"{{{ram}}}CategoryCode")
    category.text = "AA" if vat_rate < 20.0 else "S"
    rate_elem = ET.SubElement(tax_elem, f"{{{ram}}}RateApplicablePercent")
    rate_elem.text = f"{vat_rate:.2f}"

    # Récapitulatif Monétaire Global
    monetary_sum = ET.SubElement(settlement, f"{{{ram}}}SpecifiedTradeSettlementHeaderMonetarySummation")
    line_total = ET.SubElement(monetary_sum, f"{{{ram}}}LineTotalAmount")
    line_total.text = f"{tot_ht:.2f}"
    tax_basis_tot = ET.SubElement(monetary_sum, f"{{{ram}}}TaxBasisTotalAmount")
    tax_basis_tot.text = f"{tot_ht:.2f}"
    tax_tot = ET.SubElement(monetary_sum, f"{{{ram}}}TaxTotalAmount", currencyID="EUR")
    tax_tot.text = f"{tot_tva:.2f}"
    grand_total = ET.SubElement(monetary_sum, f"{{{ram}}}GrandTotalAmount")
    grand_total.text = f"{tot_ttc:.2f}"
    due_total = ET.SubElement(monetary_sum, f"{{{ram}}}DuePayableAmount")
    due_total.text = f"{tot_ttc:.2f}"

    xml_bytes = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    return xml_bytes
