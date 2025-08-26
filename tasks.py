from robocorp.tasks import task
from robocorp import browser, log
from RPA.PDF import PDF
from RPA.Tables import Tables
from RPA.Archive import Archive
from RPA.HTTP import HTTP
from pathlib import Path

@task
def order_robots_from_RobotSpareBin():
    """Orders robots from RobotSpareBin Industries Inc."""
    log.info("Starting robot ordering process")
    download_file()
    
    csv_file = "orders.csv"
    csv_orders = get_orders(csv_file)
    log.info(f"Found {len(csv_orders)} orders in CSV")

    for csv_order in csv_orders:
        create_order_process(csv_order)  # fills form & clicks "Order"
        success = False
        for attempt in range(1, 4):  # Max 3 attempts 
            if save_order_as_PDF():
                success = True
                break
            log.warn(f"Order failed. Retrying {attempt}/4)")
            click_order()
        
        if not success:
            log.error(f"Order {csv_order} failed after retry {attempt} times")
            close_robot_order_website()
    
    create_zip_file_of_receipt()

# ------- Page helper -------

# Open the robot order website 
def open_robot_order_website():
    browser.goto("https://robotsparebinindustries.com/#/robot-order")

# Close pops-up
def close_annoying_modal():
    page = browser.page()
    page.click("//button[text()='OK']")

# Click button of Order
def click_order():
    page = browser.page()
    page.click("#order")

# Close robot order website after complete the order
def close_robot_order_website():
    page = browser.page()
    page.close()


# ------- CSV handling -------

# Download the orders file
def download_file():
    url = "https://robotsparebinindustries.com/orders.csv"
    http = HTTP()
    http.download(url, overwrite= True)

# Read table from an CSV
def get_orders(csv_file):
    library = Tables()
    orders = library.read_table_from_csv(csv_file)
    return orders 

# Fill data to correct fields
def fill_head_field(number):
    page = browser.page()
    page.select_option("#head", str(number))
def fill_body_field(number):
    page = browser.page()
    page.click(f"input[name='body'][value='{number}']")
def fill_leg_field(number):
    page = browser.page()
    page.fill("input[placeholder='Enter the part number for the legs']", str(number))
def fill_address_field(text):
    page = browser.page()
    page.fill("input[placeholder='Shipping address']", str(text))

# Fill and submit one order from CSV row
def create_order_process(csv_order): 
    log.info(f"Processing order: {csv_order}")
    open_robot_order_website()
    close_annoying_modal()
    fill_head_field(csv_order["Head"])
    fill_body_field(csv_order["Body"])
    fill_leg_field(csv_order["Legs"])
    fill_address_field(csv_order["Address"])
    click_order()

# Save screenshot of bot image and get the screenshot path
def screenshot_robot(order_number):
    page = browser.page()
    screenshot_path = "output/screenshots/{0}.png".format(order_number)
    page.locator("#robot-preview-image").screenshot(path=screenshot_path)
    return screenshot_path

# Embed screenshot to receipt pdf
def embed_screenshot_to_receipt(screenshot_path, pdf_path):
    pdf = PDF()
    pdf.add_watermark_image_to_pdf(image_path=screenshot_path, 
                                   source_path=pdf_path, 
                                   output_path=pdf_path)

# Save the order receipt as the PDF format
def save_order_as_PDF():
    page = browser.page()
    badge = page.locator("p.badge.badge-success")
    
    if badge.count() > 0:
        order_number = badge.inner_text().strip()
        log.info(f"Saving receipt of order {order_number}")
        
        screenshot_path = screenshot_robot(order_number)        
        pdf_path = f"output/receipts/{order_number}.pdf"
        
        html = page.locator("#receipt").inner_html()
        PDF().html_to_pdf(f"<html><body>{html}</body></html>",pdf_path)
        
        embed_screenshot_to_receipt(screenshot_path, pdf_path)
        
        page.click("//button[text()='Order another robot']")
        return True
    else:
        return False    

# ------- Create Zip file -------
def create_zip_file_of_receipt():
    """Create a ZIP file of receipt PDF files"""
    log.info(f"Creating ../output/receipts.zip")
    lib = Archive()
    lib.archive_folder_with_zip('./output/receipts', "./output/receipts.zip" )