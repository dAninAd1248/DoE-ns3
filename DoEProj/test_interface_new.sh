#!/bin/bash

# ==========================================
# INITIAL USER AUTHENTICATION & GREETING
# ==========================================
whiptail --title "Hello curious user!" --msgbox "Welcome to the DoE Project Testbed beta interface!" 8 78

username=$(whiptail --inputbox "Please enter your name:" 8 78 --title "User" 3>&1 1>&2 2>&3)
whiptail --title "Hello!" --msgbox "Nice to meet you, $username!" 8 78

password=$(whiptail --passwordbox "Lend your credentials here to verify authentication:" 8 78 --title "Password" 3>&1 1>&2 2>&3)
whiptail --title "Verification Successful" --msgbox "Authentication successful! Hello, $username!" 8 78

# ==========================================
# MAIN TESTBED SELECTION MENU
# ==========================================
while true; do
    which_area=$(whiptail --title "DoE Project Testbed - $username" --menu "What would you want to do, $username?" 16 78 4 \
        "1" "Run Tests" \
        "2" "View Output / Logs" \
        "3" "Exit" 3>&1 1>&2 2>&3)

    # Break loop if user presses ESC or Cancel
    if [ $? -ne 0 ]; then
        break
    fi

    case $which_area in
        "1")
            # --------------------------------------
            # 1. RUN TESTS
            # --------------------------------------
            while true; do
                choice=$(whiptail --title "Run Tests" --menu "What would you want to run tests on?" 16 78 4 \
                    "1" "Digital Twin Testbed" \
                    "2" "Microgrid Testbed" \
                    "3" "Back to Main Menu" 3>&1 1>&2 2>&3)

                if [ $? -ne 0 ]; then
                    break
                fi

                case $choice in
                    #--------------------------------------
                    # DIGITAL TWIN SIMULATIONS
                    #--------------------------------------
                    "1")
                        while true; do
                            sub_choice=$(whiptail --title "Digital Twin Simulations" --menu "Please choose a simulation to run:" 15 78 3 \
                                "1" "Run Custom Test" \
                                "2" "View Output / Logs" \
                                "3" "Back" 3>&1 1>&2 2>&3)

                            if [ $? -ne 0 ]; then
                                break
                            fi

                            case $sub_choice in
                                "1")
                                    latency=$(whiptail --title "Run Custom Test" --inputbox "Latency (ms):" 8 78 3>&1 1>&2 2>&3)
                                    bandwidth=$(whiptail --title "Run Custom Test" --inputbox "Bandwidth (Mbps):" 8 78 3>&1 1>&2 2>&3)
                                    packet_loss=$(whiptail --title "Run Custom Test" --inputbox "Packet Loss (%):" 8 78 3>&1 1>&2 2>&3)
                                    jitter=$(whiptail --title "Run Custom Test" --inputbox "Jitter (ms):" 8 78 3>&1 1>&2 2>&3)
                                    whiptail --title "Run Custom Test" --msgbox "You are about to select a cyber attack.\n To select a cyber attack, use your arrow keys to move and spacebar to select the attack then enter to confirm." 8 78
                                    cyber_attack=$(whiptail --title "Run Custom Test" --radiolist "Select a cyber attack:" 12 78 4 \
                                        "DoS Attack" "DoS Attack" OFF \
                                        "MITM Attack" "MITM Attack" OFF \
                                        "Replay Attack" "Replay Attack" OFF \
                                        "No Attack" "No Attack" ON \
                                        3>&1 1>&2 2>&3)

                                    whiptail --title "Run Custom Test" --msgbox "Latency: $latency (ms) \nBandwidth: $bandwidth (Mbps) \nPacket Loss: $packet_loss (%) \nJitter: $jitter (ms) \nCyber Attack: $cyber_attack" 12 78
                                    {
                                        for ((i = 0 ; i <= 100 ; i+=5)); do
                                            sleep 0.1
                                            echo $i
                                            done
                                    } | whiptail --gauge "Running custom test with specified parameters..." 6 50 0

                                    whiptail --title "Run Custom Test" --msgbox "Custom test completed successfully. If you'd like to view the output or logs, please go to the view output/logs section." 8 78
                                    ;;
                                "2")
                                    {
                                        whiptail --title "Viewing Output / Logs" --msgbox "This feature is under development. (In here we would be able to see the pcap files to choose from)" 8 78


                                    }
                                    
                                    ;;
                                "3")
                                    break
                                    ;;
                            esac
                        done
                        ;;
                    "2")

                        #--------------------------------------
                        # MICROGRID SIMULATIONS
                        #--------------------------------------
                        while true; do
                            sub_choice=$(whiptail --title "Microgrid Testbed" --menu "Please choose an option:" 15 78 3 \
                                "1" "Run Custom Test" \
                                "2" "View Output / Logs" \
                                "3" "Back" 3>&1 1>&2 2>&3)

                            if [ $? -ne 0 ]; then
                                break
                            fi

                            case $sub_choice in
                                "1")
                                    latency=$(whiptail --title "Run Custom Test" --inputbox "Latency (ms):" 8 78 3>&1 1>&2 2>&3)
                                    bandwidth=$(whiptail --title "Run Custom Test" --inputbox "Bandwidth (Mbps):" 8 78 3>&1 1>&2 2>&3)
                                    packet_loss=$(whiptail --title "Run Custom Test" --inputbox "Packet Loss (%):" 8 78 3>&1 1>&2 2>&3)
                                    jitter=$(whiptail --title "Run Custom Test" --inputbox "Jitter (ms):" 8 78 3>&1 1>&2 2>&3)
                                    whiptail --title "Run Custom Test" --msgbox "You are about to select a cyber attack.\n To select a cyber attack, use your arrow keys to move and spacebar to select the attack then enter to confirm." 8 78
                                    cyber_attack=$(whiptail --title "Run Custom Test" --radiolist "Select a cyber attack:" 12 78 4 \
                                        "DoS Attack" "DoS Attack" OFF \
                                        "MITM Attack" "MITM Attack" OFF \
                                        "Replay Attack" "Replay Attack" OFF \
                                        "No Attack" "No Attack" ON \
                                        3>&1 1>&2 2>&3)

                                    whiptail --title "Run Custom Test" --msgbox "Latency: $latency (ms) \nBandwidth: $bandwidth (Mbps) \nPacket Loss: $packet_loss (%) \nJitter: $jitter (ms) \nCyber Attack: $cyber_attack" 12 78
                                    {
                                        for ((i = 0 ; i <= 100 ; i+=5)); do
                                            sleep 0.1
                                            echo $i
                                            done
                                    } | whiptail --gauge "Running custom test with specified parameters..." 6 50 0

                                    whiptail --title "Run Custom Test" --msgbox "Custom test completed successfully. If you'd like to view the output or logs, please go to the view output/logs section." 8 78
                                    ;;
                                "2")
                                    whiptail --title "Viewing Output / Logs" --msgbox "This feature is under development. (In here we would be able to see the pcap files to choose from)" 8 78
                                    ;;
                                "3")
                                    break
                                    ;;
                            esac
                        done
                        ;;
                    "3")
                        break
                        ;;
                    "4")
                        break
                        ;;
                esac
            done
            ;;

        "2")
            # --------------------------------------
            # 2. VIEW OUTPUT / LOGS
            # --------------------------------------
            while true; do
                choice=$(whiptail --title "Choose device" --menu "Welcome, $username! Please choose which device to view outputs/logs for:" 16 78 4 \
                    "1" "Digital Twin Testbed" \
                    "2" "Microgrid Testbed" \
                    "3" "Back to Main Menu" 3>&1 1>&2 2>&3)

                if [ $? -ne 0 ]; then
                    break
                fi

                case $choice in
                    "1")
                         whiptail --title "Viewing Output / Logs" --msgbox "This feature is under development. (In here we would be able to see the pcap files to choose from)" 8 78

                            # This feature is under development
                            ;;
                    "2")
                        whiptail --title "Viewing Output / Logs" --msgbox "This feature is under development. (In here we would be able to see the pcap files to choose from)" 8 78

                            # This feature is under development
                            ;;
                    "3")
                        break
                        ;;
                esac
            done
            ;;

        "3")
            # --------------------------------------
            # 3. EXIT SCRIPT
            # --------------------------------------
            whiptail --title "Exit" --msgbox "Awe.. Hate to see you go, $username... Goodbye!" 8 78
            break
            ;;
    esac
done

echo "Exiting DoE Project Testbed script..."