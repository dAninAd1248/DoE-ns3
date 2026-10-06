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
                choice=$(whiptail --title "Digital Twin Testbed" --menu "What would you want to run tests on?" 16 78 4 \
                    "1" "Digital Twin" \
                    "2" "Microgrid" \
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
                                    bandwidth=$(whiptail --title "Run Custom Test" --inputbox "Bandwidth:" 8 78 3>&1 1>&2 2>&3)
                                    packet_loss=$(whiptail --title "Run Custom Test" --inputbox "Packet Loss:" 8 78 3>&1 1>&2 2>&3)
                                    jitter=$(whiptail --title "Run Custom Test" --inputbox "Jitter:" 8 78 3>&1 1>&2 2>&3)

                                    whiptail --title "Run Custom Test" --msgbox "Latency: $latency\nBandwidth: $bandwidth\nPacket Loss: $packet_loss\nJitter: $jitter" 12 78
                                    ;;
                                "2")
                                    {
                                        for i in $(seq 0 10 100); do
                                            echo "$i"
                                            echo -e "# Progress: $i%"
                                            sleep 0.3
                                        done
                                    } | whiptail --title "False Data Injection Progress" --gauge "Running False Data Injection Attack..." 8 78 0

                                    whiptail --title "False Data Injection Attack" --msgbox "False Data Injection Attack Completed!" 8 78
                                    ;;
                                "3")
                                    break
                                    ;;
                            esac
                        done
                        ;;
                    "2")
                        whiptail --title "Digital Twin Testbed" --msgbox "Viewing Digital Twin..." 8 78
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
            # 2. MICROGRID TESTBED
            # --------------------------------------
            while true; do
                choice=$(whiptail --title "Microgrid Testbed" --menu "Welcome, $username! Please choose an option:" 16 78 4 \
                    "1" "Run Microgrid Simulations" \
                    "2" "View Microgrid Status" \
                    "3" "Analyze Microgrid Data / View pcap files" \
                    "4" "Back to Main Menu" 3>&1 1>&2 2>&3)

                if [ $? -ne 0 ]; then
                    break
                fi

                case $choice in
                    "1")
                        while true; do
                            sub_choice=$(whiptail --title "Microgrid Simulations" --menu "Please choose a simulation to run:" 15 78 3 \
                                "1" "Replay Attack" \
                                "2" "False Data Injection Attack" \
                                "3" "Back to Microgrid Menu" 3>&1 1>&2 2>&3)

                            if [ $? -ne 0 ]; then
                                break
                            fi

                            case $sub_choice in
                                "1")
                                    {
                                        for i in $(seq 0 10 100); do
                                            echo "$i"
                                            echo -e "# Progress: $i%"
                                            sleep 0.3
                                        done
                                    } | whiptail --title "Replay Attack Progress" --gauge "Running Replay Attack on Microgrid..." 8 78 0

                                    whiptail --title "Replay Attack" --msgbox "Replay Attack Completed!" 8 78
                                    ;;
                                "2")
                                    {
                                        for i in $(seq 0 10 100); do
                                            echo "$i"
                                            echo -e "# Progress: $i%"
                                            sleep 0.3
                                        done
                                    } | whiptail --title "False Data Injection Progress" --gauge "Running False Data Injection Attack on Microgrid..." 8 78 0

                                    whiptail --title "False Data Injection Attack" --msgbox "False Data Injection Attack Completed!" 8 78
                                    ;;
                                "3")
                                    break
                                    ;;
                            esac
                        done
                        ;;
                    "2")
                        whiptail --title "Microgrid Testbed" --msgbox "Viewing Microgrid..." 8 78
                        ;;
                    "3")
                        whiptail --title "Microgrid Testbed" --msgbox "Analyzing Microgrid Data / Viewing pcap files..." 8 78
                        ;;
                    "4")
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